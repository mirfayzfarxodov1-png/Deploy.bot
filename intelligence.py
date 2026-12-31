"""Optional server inference, only when explicitly configured by the operator."""
import os,re
from runtime import TOKEN
KEY=os.getenv('GROQ_API_KEY','').strip()
MODEL=os.getenv('GROQ_MODEL','openai/gpt-oss-120b')
PROMPT="""Write original Python source for the described Telegram bot. Reply in the user's language. Output code only. Do not use templates. Implement actual logic, not a description. The platform supplies Telegram transport, access control, and admin panel. Define BUTTONS as a list of up to 12 short strings and def reply(text, state): returning a nonempty plain string for every input, including /start. state is a mutable per-user dict persisted by the server. Use state.get and simple Python expressions, loops and conditions. No imports, libraries, external data, files, network, tokens, await, eval, exec, classes or printing. Use at most 100 lines. Do not claim external actions were performed. For unsupported actions tell the user what is missing."""
FULL="""Generate a complete self-contained Telegram bot as Python source code from this request.
Use pyTelegramBotAPI, with import telebot, TOKEN from os.environ["BOT_TOKEN"], numeric OWNER_ID from environment, admin-only /admin panel, optional channel membership via get_chat_member, handlers, user help, SQLite persistence and bot.infinity_polling(). Use the user's language. Do not include real credentials, unsafe execution, shell commands, or markdown fences. Limit to 140 lines."""
async def generate(client,task,full=False):
    if not KEY: raise ValueError("Server AI ulanmagan. Qurilmadagi AI ni tanlang.")
    if not isinstance(task,str) or not 6<=len(task)<=1600 or TOKEN.search(task):
        raise ValueError("Vazifani tokensiz 6–1600 belgida yozing.")
    try:
        for model in dict.fromkeys([MODEL,'openai/gpt-oss-20b']):
            payload={'model':model,'temperature':0.25,'max_completion_tokens':4200 if full else 2600,
                     'messages':[{'role':'system','content':FULL if full else PROMPT},{'role':'user','content':task}]}
            if model.startswith('openai/gpt-oss-'): payload['reasoning_effort']='low'
            r=await client.post('https://api.groq.com/openai/v1/chat/completions',
                                headers={'Authorization':'Bearer '+KEY},json=payload,timeout=25)
            if r.status_code!=404: break
        if r.status_code!=200:
            print('Groq response status',r.status_code,flush=True)
            raise RuntimeError
        item=r.json()['choices'][0]
        if item.get('finish_reason')=='length': raise ValueError
        data=item['message']['content']
        found=re.search(r'```(?:python|py)?\s*(.*?)```',data,re.S)
        code=(found.group(1) if found else data).strip()
        if not code or TOKEN.search(code): raise ValueError
        if full:
            import ast
            ast.parse(code)
        return code
    except Exception:
        raise ValueError("AI javob bermadi. Kalit, model yoki bepul limitni tekshiring.") from None
