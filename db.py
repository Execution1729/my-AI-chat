from psycopg2.extras import Json
from config import get_db_connection
import streamlit as st

def load_sessions(): # 去数据库查所有session_name展示历史记录
        try:
            conn = get_db_connection()
            cur = conn.cursor()
        # 注意：这里的表名如果是大写，要加双引号，比如 "Chat_History"
            cur.execute('SELECT DISTINCT session_name FROM chat_history ORDER BY session_name DESC;') # 使用 PostgreSQL 语法
            rows = cur.fetchall()
            cur.close()
            conn.close()
            return [row[0] for row in rows]
        except Exception as e:
            st.error(f"列表获取失败: {e}")
            return []

def load_session(session_name):  # 点击历史记录时把数据库的信息拉回并更新到 st.session_state
        try:
            conn = get_db_connection()
            cur = conn.cursor()  # %s 防止 SQL注入攻击
            cur.execute('SELECT characteristic, messages FROM chat_history WHERE session_name = %s;', (session_name,))
            row = cur.fetchone()
            cur.close()
            conn.close()
        
            if row:
                st.session_state.characteristic = row[0]
                st.session_state.messages = row[1] # 这里 psycopg2 会自动把 jsonb 转回 python 字典
                st.session_state.current_session = session_name
        except Exception as e:
            st.error(f"会话加载失败: {e}")

def save_session(session_name,characteristic,messages):
        if not st.session_state.current_session or len(st.session_state.messages) == 0:
            return
        if st.session_state.current_session:
            try:
                conn = get_db_connection()
                cur = conn.cursor()
            # 使用 PostgreSQL 的 UPSERT 语法 (ON CONFLICT)
                cur.execute('''
                INSERT INTO chat_history (session_name, characteristic, messages)
                VALUES (%s, %s, %s)
                ON CONFLICT (session_name) DO UPDATE 
                SET characteristic = EXCLUDED.characteristic, 
                    messages = EXCLUDED.messages;
            ''', (
                    st.session_state.current_session, 
                    st.session_state.characteristic, 
                    Json(st.session_state.messages) # 必须用 Json() 包装一下,数据库字段是Jsonb,列表不能存，要转
            ))
                conn.commit() # upload to database
                cur.close()
                conn.close()
            except Exception as e:
                st.error(f"保存会话失败: {e}")

def delete_session(session_name):
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute('DELETE FROM chat_history WHERE session_name = %s;', (session_name,))
            conn.commit()
            cur.close()
            conn.close()
        
            if session_name == st.session_state.current_session:
                st.session_state.messages = []
                st.session_state.current_session = ""
        except Exception as e:
            st.error(f"会话删除失败: {e}")