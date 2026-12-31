// Dedicated worker: no BotMakon session, user token or project files are passed in.
let pipe
const send=(status,more={})=>postMessage({status,...more})
async function engine(){
 if(pipe)return pipe
 send('AI kutubxonasi yuklanmoqda…')
 const {pipeline,env}=await import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1')
 env.allowLocalModels=false
 env.backends.onnx.wasm.numThreads=1
 env.backends.onnx.wasm.proxy=false
 const loading={}
 pipe=await pipeline('text-generation','onnx-community/Qwen2.5-Coder-0.5B-Instruct',{
  device:'wasm',dtype:'q8',progress_callback(p){
   if(p.status==='progress'){
    loading[p.file]=p.loaded||0
    const size=Math.round(Object.values(loading).reduce((x,y)=>x+y,0)/1048576)
    send('Qwen Coder yuklanmoqda · '+size+' MB')
   }
  }
 })
 return pipe
}
self.onmessage=async({data})=>{
 try{
  const gen=await engine()
  send('AI Python kodini yozmoqda…')
  const instruction=data.full?
   'You are a Python developer. Write a complete standalone Telegram bot in one Python file using pyTelegramBotAPI (import telebot). Use os.environ["BOT_TOKEN"] and never hardcode tokens. Include handlers and bot.infinity_polling(). No markdown, no commentary.':
   'Write Python code for a Telegram message handler. Use the language of the request for all replies. Only Python code, no markdown. No imports, no libraries, no class, no print, no API requests. Define BUTTONS as a list of short strings. Define def reply(text, state): where text is a string and state is a persistent per-user dict. Return a string on every path, including /start. Implement the requested logic using only built-in Python. Never start a server.'
  const task='Answer questions conversationally. For changes return complete updated code. '+JSON.stringify(data.history||[]).slice(-750)+' Current code: '+(data.src||'').slice(0,3200)+' Request: '+data.task
  const result=await gen([{role:'system',content:instruction},{role:'user',content:task}],{max_new_tokens:data.full?1400:768,do_sample:false,return_full_text:false,repetition_penalty:1.06})
  let output=result[0].generated_text
  if(Array.isArray(output))output=output.at(-1).content
  let code=(output.match(/```(?:python|py)?\s*([\s\S]*?)(?:```|$)/i)?.[1]||output).trim()
  if(!data.full&&!/^def reply\(/m.test(code)&&code.match(/^def /gm)?.length===1){
   code=code.replace(/^def [a-zA-Z_]\w*\((text(?:,\s*state)?)\):/m,'def reply($1):')
  }
  if(!code)throw Error()
  send('Tayyor',{code})
 }catch(e){send('AI ni ishga tushirib bo‘lmadi. Internet, bo‘sh xotira va brauzerda WebAssembly ishlashini tekshiring.',{failed:true})}
}
