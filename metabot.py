import streamlit as st
import trino
import pandas as pd
import google.generativeai as genai

# 1. Cấu hình Gemini API (Điền Key của bạn vào đây)
genai.configure(api_key="AIzaSyCwYNGzTnPIlhceuR1PDk5e3EodDZa10ww")
model = genai.GenerativeModel('gemini-2.5-flash')

# 2. Định nghĩa Schema để AI hiểu cấu trúc dữ liệu
SCHEMA_PROMPT = """
Bạn là một chuyên gia Data Engineer. Hãy chuyển câu hỏi của người dùng thành câu lệnh SQL chạy trên Trino.
Cấu trúc database (catalog: iceberg, schema: test_schema) gồm 2 bảng:
1. Bảng users (id integer, name varchar, age integer)
2. Bảng orders (order_id integer, user_id integer, category varchar, amount double, order_date date)

Quy tắc: 
- Chỉ trả về duy nhất câu lệnh SQL, không giải thích, không dùng markdown.
- Luôn truy vấn với prefix đầy đủ: iceberg.test_schema.tên_bảng
"""

def get_sql_from_llm(question):
    # Nối prompt hệ thống và câu hỏi lại với nhau
    full_prompt = f"{SCHEMA_PROMPT}\n\nCâu hỏi: {question}\nCâu lệnh SQL:"
    
    # Gọi Gemini chính chủ
    response = model.generate_content(full_prompt)
    
    # Làm sạch kết quả (bỏ dấu code block nếu AI lỡ sinh ra)
    return response.text.strip().replace("```sql", "").replace("```", "")

def run_query(sql):
    conn = trino.dbapi.connect(
        host='localhost',
        port=8080,
        user='admin',
        catalog='iceberg',
        schema='test_schema'
    )
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    columns = [desc[0] for desc in cur.description]
    return pd.DataFrame(rows, columns=columns)

# 3. Giao diện Chatbot với Streamlit
st.title("🤖 Metabot - Hỏi đáp dữ liệu Lakehouse")

question = st.text_input("Hỏi bất kỳ điều gì về dữ liệu (VD: Tổng doanh thu theo danh mục là bao nhiêu?):")

if st.button("Phân tích"):
    if question:
        try:
            st.info("Đang dịch sang SQL bằng Gemini...")
            sql_query = get_sql_from_llm(question)
            st.code(sql_query, language="sql")
            
            st.info("Đang truy vấn Trino...")
            df = run_query(sql_query)
            st.success("Hoàn thành!")
            st.dataframe(df)
        except Exception as e:
            st.error(f"Có lỗi xảy ra: {e}")