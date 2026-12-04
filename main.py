import streamlit as st
import config  # 解耦
import llm
import db
from datetime import datetime, timezone, timedelta
import data_visible.data_app as data_app
import pandas as pd
import plotly.express as px

if "information_search" not in st.session_state:
    st.session_state.information_search = "信息查询"

if "characteristic" not in st.session_state:
    st.session_state.characteristic = "内敛且礼貌，不轻浮"

if "current_session" not in st.session_state:
    st.session_state.current_session = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )  # 年 月 日 时 分 秒

if "messages" not in st.session_state:
    st.session_state.messages = []  # streamlit的记忆，否则会导致记录丢失

if "rag_messages" not in st.session_state:
    st.session_state.rag_messages = []

st.set_page_config(page_title="AI助手", layout="wide")


def handle_new_chat():
    if st.session_state.get("messages"):
        db.save_session(
            st.session_state.current_session,
            st.session_state.characteristic,
            st.session_state.messages,
        )
        st.session_state.messages = []
        st.session_state.current_session = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


with st.sidebar:
    st.header("⚙️ 模式选择")
    app_mode = st.radio(
        "单击以选择:", ["💬 一起聊聊天吧 ", "📚 文档内容解疑 (RAG)", "📊 数据可视化"]
    )
    st.divider()

if app_mode == "💬 一起聊聊天吧 ":
    st.title("💬 Dear DeepSeek")
    system_prompt = "你是DeepSeek,内敛礼貌，不轻浮，能与人共情却又带有一丝理性。"
    with st.sidebar:  # 网页面板设定
        st.button("新建对话", width="stretch", on_click=handle_new_chat)
        st.text("会话历史")
        session_list = db.load_sessions()
        for session in session_list:
            col1, col2 = st.columns([4, 1])
            with col1:

                def handle_load(s_name=session):
                    db.save_session(
                        st.session_state.current_session,
                        st.session_state.characteristic,
                        st.session_state.messages,
                    )
                    db.load_session(s_name)

                st.button(
                    session,
                    width="stretch",
                    key=f"load_{session}",
                    on_click=handle_load,
                )
            with col2:

                def handle_delete(s_name=session):
                    db.delete_session(s_name)
                    st.rerun()

                st.button(
                    "❌️",
                    width="stretch",
                    key=f"delete_{session}",
                    on_click=handle_delete,
                )
        st.divider()
        st.text_input("信息查询", placeholder="请输入查询信息")
        st.text_area("性格", placeholder="请输入性格", key="characteristic")

    st.title("")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("今天有什么可以帮到您的？"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)  # 显示prompt
        with st.chat_message("assistant"):
            response = llm.chat_normal(prompt, system_prompt, st.session_state.messages)
            response_message = st.empty()
            full_response = ""

        for chunk in response:
            if chunk.choices[0].delta.content is not None:
                content = chunk.choices[0].delta.content
                full_response += content
                response_message.markdown(full_response + "▌")
                response_message.markdown(full_response)
                st.session_state.messages.append(
                    {"role": "assistant", "content": full_response}
                )
                db.save_session(
                    st.session_state.current_session,
                    st.session_state.characteristic,
                    st.session_state.messages,
                )

elif app_mode == "📚 文档内容解疑 (RAG)":
    st.title("📚 文档助手")
    with st.sidebar:
        uploaded_file = st.file_uploader("上传 PDF 文件", type=["pdf"])
        if uploaded_file is not None:
            vectorstore = llm.process_pdf(uploaded_file.getvalue())
            st.success("✅ 文档已就绪！")
    st.title("有什么需要我帮助的吗?")

    if uploaded_file is None:
        st.info(" 请先在左侧上传 PDF 文件 ")
    else:
        if "rag_messages" not in st.session_state:
            st.session_state.rag_messages = []

    # 渲染 RAG 的历史记录
    for message in st.session_state.rag_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("针对文档提问..."):
        st.session_state.rag_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("正在查阅文档..."):
                response = llm.chat_rag(prompt, vectorstore)
                response_message = st.empty()
                full_response = ""
                for chunk in response:
                    if chunk.choices[0].delta.content is not None:
                        full_response += chunk.choices[0].delta.content
                        response_message.markdown(full_response + "▌")
            response_message.markdown(full_response)
            st.session_state.rag_messages.append(
                {"role": "assistant", "content": full_response}
            )
elif app_mode == "📊 数据可视化":
    st.title("📊 极简数据分析板")
    with st.sidebar:
        st.subheader("数据上传")
        uploaded_file = st.file_uploader(
            "请放入csv文件", type=["csv"], key="data_uploader"
        )
        if uploaded_file is not None:
            df = pd.read_csv(uploaded_file)
            st.subheader("数据预览")
            st.dataframe(df.head())
            columns = df.columns.tolist()
            if len(columns) >= 2:
                x_col = st.selectbox("请选择 X 轴（横轴）数据：", columns)
                y_col = st.selectbox("请选择 Y 轴（纵轴）数据：", columns)
                st.subheader("可视化图表")
                try:
                    fig = px.bar(df, x=x_col, y=y_col, title=f"{x_col} 与 {y_col} 的关系图")
                    st.plotly_chart(fig, use_container_width=True)
                except Exception as e:
                    st.error(f"画图失败，请检查你选的数据类型是否合适。报错信息：{e}")
            else:
                st.warning("数据列表太少,无法画图")
            
            st.divider()
            st.subheader("🤖 AI 数据洞察")
            if st.button("让 AI 分析这份数据"):
                with st.spinner("AI 正在苦读数据中..."):
                    # 第一步：用 Pandas 简单提取数据特征，转成字符串（别把整个大表格传给模型，太贵且会超上下文）
                    # describe() 会给出：count(数量), mean(均值), std(标准差), min(最小), max(最大) 等
                    data_summary = df.head(10).to_csv(
                        index=False
                    )  # describe()汇总,不能把整个表格丢给大模型

                    # 或者你可以取前 10 行数据（如果数据不大）
                    # data_summary = df.head(10).to_markdown()

                    # 第二步：组装 Prompt
                    prompt = f"""
                    我是一个数据分析助手。请你根据以下的数据统计摘要，用中文写一段简短但专业的商业分析报告。
                    指出数据的整体趋势、异常值，或者可能存在的商业机会。
                    
                    【数据摘要】：
                    {data_summary}
                    """
                    # 第三步：调用我们之前在 llm.py 里写好的 chat_normal 函数
                    # 注意：因为我们不需要流式输出，也不存历史记录，直接拿结果就行
                    response = llm.chat_normal(
                        prompt, "你是一个专业的数据分析师。", []
                    )  # 重构的威力，直接调起

                    # 第四步：因为是流式返回，我们要把它拼接起来显示
                    with st.chat_message("assistant"):
                        response_message = st.empty()
                        full_response = ""
                        for chunk in response:
                            if chunk.choices[0].delta.content is not None:
                                full_response += chunk.choices[0].delta.content
                                response_message.markdown(full_response + "▌")
                        response_message.markdown(full_response)
        else:
            st.info("请先上传CSV文件")
