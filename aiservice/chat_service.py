from gemini_client import ask_gemini
conversation_history = []
def chat_with_ai(message):

    global conversation_history

    conversation_history.append(message)

    # chỉ giữ 10 câu gần nhất
    if len(conversation_history) > 10:
        conversation_history.pop(0)

    history_text = "\n".join(conversation_history)

    from main import get_clustered_df

    df = get_clustered_df()
    cars = []

    for _, row in df.head(20).iterrows():
        cars.append({
            "title": row["tieu_de"],
            "price": row["gia"],
            "fuel": row["nhien_lieu"],
            "year": row["nam_sx"]
        })

    prompt = f"""
Lịch sử câu hỏi của khách:

{history_text}

Câu hỏi hiện tại:

{message}

Danh sách xe:

{cars}

Phải xem xét toàn bộ lịch sử câu hỏi khi trả lời.
Chỉ được đề xuất xe trong danh sách.
Giải thích lý do lựa chọn.
"""

    return ask_gemini(prompt)