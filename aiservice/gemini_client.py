import os
from openai import OpenAI

client = OpenAI(
    api_key="sk-eCfrDiPgRiMzesKj8e2b118833Cf4c71B9Aa81B3F89bCd7e",
    base_url="https://api.sv2.llm.ai.vn/v1"
)

def ask_gemini(prompt: str):

    response = client.chat.completions.create(
        model="openai:gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": "Bạn là chuyên gia tư vấn ô tô."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3
    )

    return response.choices[0].message.content