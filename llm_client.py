from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, MAX_TOKENS

client = Groq(api_key=GROQ_API_KEY)

def call_llm(system_prompt: str, user_prompt: str) -> str:
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        max_tokens=MAX_TOKENS
    )
    return completion.choices[0].message.content