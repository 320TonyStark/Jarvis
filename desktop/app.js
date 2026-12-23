const $=s=>document.querySelector(s);const $$=s=>[...document.querySelectorAll(s)];
const state={base:sessionStorage.getItem("jarvisBase")||"http://127.0.0.1:8765",token:sessionStorage.getItem("jarvisToken")||"",tasks:[],health:null};
let installPrompt=null;
const installButton=$("#install-app");
$("#open-game-diagnostics").addEventListener("click",()=>{window.open("/diagnostics.html","jarvis-game-diagnostics","popup,width=1280,height=900,resizable=yes,scrollbars=yes")});
window.addEventListener("beforeinstallprompt",event=>{
  event.preventDefault();
  installPrompt=event;
  installButton.hidden=false;
});
window.addEventListener("appinstalled",()=>{
  installPrompt=null;
  installButton.hidden=true;
});
installButton.addEventListener("click",async()=>{
  if(!installPrompt)return;
  installButton.disabled=true;
  try{
    await installPrompt.prompt();
    await installPrompt.userChoice;
    installPrompt=null;
    installButton.hidden=true;
  }finally{
    installButton.disabled=false;
  }
});
const $unusedInstallGuard=()=>{};
function setNotice(id,message,error=false){const el=$(id);el.textContent=message;el.style.color=error?"#f49a9a":"#79d8ae"}
function api(path,options={}){if(!state.token)throw new Error("Add your local control token in Settings first.");return fetch(state.base.replace(/\/$/,"")+path,{...options,headers:{"Authorization":"Bearer "+state.token,"Content-Type":"application/json",...(options.headers||{})}}).then(async r=>{const data=await r.json().catch(()=>({error:"Invalid server response"}));if(!r.ok)throw new Error(data.detail||data.error||"Request failed ("+r.status+")");return data})}
function go(view){$$(".page").forEach(p=>p.classList.toggle("hidden",p.id!=="view-"+view));$$(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.view===view));$("#page-crumb").textContent=view.toUpperCase();if(view==="tasks")renderTasks("#all-tasks");if(view==="activity")renderTasks("#activity-list")}
$$("[data-view]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.view)));
function statusClass(s){return ["queued","leased","completed","failed"].includes(s)?s:""}
function taskMarkup(t){const d=new Date((t.created_at||0)*1000);return '<div class="task-row"><div><div class="task-title">'+escapeHtml(t.title)+'</div><div class="task-meta">'+escapeHtml(t.task_id||"")+' · '+(d.toLocaleString())+'</div></div><span class="status '+statusClass(t.status)+'">'+escapeHtml(t.status)+'</span><span class="task-meta">'+Number(t.attempts||0)+' attempt(s)</span></div>'}
function escapeHtml(v){return String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function renderTasks(target){const el=$(target);if(!state.tasks.length){el.innerHTML='<div class="empty">No tasks yet. Queue your first assignment above.</div>';return}el.innerHTML=state.tasks.slice().reverse().map(taskMarkup).join("")}
function updateStats(){const counts={queued:0,leased:0,completed:0,failed:0};state.tasks.forEach(t=>{if(counts[t.status]!==undefined)counts[t.status]++});$("#stat-queued").textContent=counts.queued;$("#stat-running").textContent=counts.leased;$("#stat-completed").textContent=counts.completed;$("#stat-failed").textContent=counts.failed;renderTasks("#recent-tasks");renderTasks("#all-tasks");renderTasks("#activity-list")}
async function refresh(){if(!state.token)return;try{const [health,tasks]=await Promise.all([api("/v1/health"),api("/v1/tasks?limit=100")]);state.health=health;state.tasks=tasks.tasks||[];$("#connection-dot").classList.add("online");$("#connection-label").textContent="Connected";$("#api-state").textContent="ONLINE";$("#queue-state").textContent="READY";$("#worker-state").textContent="UNKNOWN";updateStats();await refreshWorkforce();return true}catch(e){$("#connection-dot").classList.remove("online");$("#connection-label").textContent="Disconnected";$("#api-state").textContent="OFFLINE";$("#queue-state").textContent="—";$("#worker-state").textContent="UNKNOWN";setNotice("#task-notice",e.message,true);return false}}
$("#task-form").addEventListener("submit",async e=>{e.preventDefault();const title=$("#task-title").value.trim();if(!title)return;const button=e.submitter;button.disabled=true;try{await api("/v1/tasks",{method:"POST",body:JSON.stringify({title})});$("#task-title").value="";setNotice("#task-notice","Task added to Jarvis's queue.");await refresh()}catch(err){setNotice("#task-notice",err.message,true)}finally{button.disabled=false}});
$("#settings-form").addEventListener("submit",async e=>{e.preventDefault();state.base=$("#api-url").value.trim();state.token=$("#api-token").value.trim();sessionStorage.setItem("jarvisBase",state.base);sessionStorage.setItem("jarvisToken",state.token);try{const connected=await refresh();if(!connected){setNotice("#settings-notice","Could not connect. Check the token and make sure Jarvis Desktop is running.",true);return}setNotice("#settings-notice","Connection saved for this browser session.");go("overview")}catch(err){setNotice("#settings-notice",err.message,true)}});
$("#new-task-button").addEventListener("click",()=>{go("overview");$("#task-title").focus()});$("#refresh-activity").addEventListener("click",refresh);
$("#api-url").value=state.base;$("#api-token").value=state.token;
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}));
async function bootstrap(){
  $("#api-url").value=location.origin;
  try{
    const response=await fetch("/app-config",{cache:"no-store"});
    if(!response.ok)throw new Error("Local app configuration is unavailable.");
    const config=await response.json();
    if(typeof config.token!=="string"||config.token.length<32)throw new Error("Invalid local app configuration.");
    state.base=location.origin;state.token=config.token;
    sessionStorage.setItem("jarvisBase",state.base);sessionStorage.setItem("jarvisToken",state.token);
    $("#api-token").value=state.token;
    const connected=await refresh();
    if(!connected)throw new Error("Jarvis local service did not respond.");
  }catch(error){
    if(state.token&&await refresh())return;
    setNotice("#task-notice","Jarvis is not connected. Start Jarvis Desktop and reload this page.",true);
    $("#recent-tasks").innerHTML='<div class="empty">Start Jarvis Desktop from your app launcher, then reload this page.</div>';
  }
}
bootstrap();
setInterval(refresh,5000);


// Local chat: the browser sends a short conversation history to the authenticated
// Jarvis endpoint; Ollama inference stays on this Chromebook.
const chatHistory=[];
const chatMessages=$("#chat-messages");
function addChatMessage(role,content){
  const article=document.createElement("article");
  article.className="chat-message "+role;
  const avatar=document.createElement("div");
  avatar.className="chat-avatar";
  avatar.textContent=role==="assistant"?"J":"YOU";
  const bubble=document.createElement("div");
  bubble.className="chat-bubble";
  const name=document.createElement("b");
  name.textContent=role==="assistant"?"Jarvis":"You";
  const text=document.createElement("div");
  text.className="chat-content";
  if(role==="assistant"&&typeof window.renderJarvisMarkdown==="function")text.innerHTML=window.renderJarvisMarkdown(content);
  else text.textContent=content;
  bubble.append(name,text);
  article.append(avatar,bubble);
  chatMessages.append(article);
  chatMessages.scrollTop=chatMessages.scrollHeight;
}
$("#chat-form").addEventListener("submit",async event=>{
  event.preventDefault();
  const input=$("#chat-input");
  const button=$("#chat-send");
  const message=input.value.trim();
  if(!message)return;
  if(!state.token){
    setNotice("#chat-notice","Connect Jarvis first. Open Settings and save your local control token.",true);
    return;
  }
  chatHistory.push({role:"user",content:message});
  addChatMessage("user",message);
  input.value="";
  button.disabled=true;
  setNotice("#chat-notice","Jarvis is thinking…");
  try{
    const result=await api("/v1/chat",{method:"POST",body:JSON.stringify({messages:chatHistory.slice(-12)})});
    const reply=String(result.reply||"");
    chatHistory.push({role:"assistant",content:reply});
    addChatMessage("assistant",reply);
    if(chatHistory.length>12)chatHistory.splice(0,chatHistory.length-12);
    setNotice("#chat-notice","Answered locally by "+(result.model||"your Ollama model")+".");
  }catch(error){
    chatHistory.pop();
    setNotice("#chat-notice",error.message.includes("local_model_unavailable")
      ?"Could not reach Ollama. Make sure Ollama is running and the selected model is installed."
      :error.message,true);
  }finally{
    button.disabled=false;
    input.focus();
  }
});
$("#chat-input").addEventListener("keydown",event=>{
  if(event.key==="Enter"&&!event.shiftKey){
    event.preventDefault();
    $("#chat-form").requestSubmit();
  }
});
$("#clear-chat").addEventListener("click",()=>{
  chatHistory.length=0;
  chatMessages.replaceChildren();
  const welcome=document.createElement("div");
  welcome.className="chat-message assistant";
  const avatar=document.createElement("div");
  avatar.className="chat-avatar";
  avatar.textContent="J";
  const bubble=document.createElement("div");
  bubble.className="chat-bubble";
  const name=document.createElement("b");
  name.textContent="Jarvis";
  const text=document.createElement("p");
  text.textContent="Conversation cleared. What would you like to discuss?";
  bubble.append(name,text);
  welcome.append(avatar,bubble);
  chatMessages.append(welcome);
  setNotice("#chat-notice","This browser conversation was cleared.");
});


// The workforce view is backed by the same durable SQLite queue as the worker.
// Seeding creates real first-round studio tasks; it does not pretend all role
// identities are simultaneously running processes.
let workforceBusy=false;
async function refreshWorkforce(){
  if(!state.token)return;
  try{
    const data=await api("/v1/workforce");
    const studios=Array.isArray(data.studios)?data.studios:[];
    const counts={queued:0,leased:0,completed:0,failed:0};
    studios.forEach(item=>{if(Object.prototype.hasOwnProperty.call(counts,item.status))counts[item.status]++});
    $("#workforce-total").textContent=String(studios.length||10);
    $("#workforce-queued").textContent=String(counts.queued);
    $("#workforce-running").textContent=String(counts.leased);
    $("#workforce-finished").textContent=String(counts.completed);
    const host=$("#workforce-studios");
    if(!studios.length){host.innerHTML='<div class="empty">No studio status is available yet.</div>';return}
    host.innerHTML=studios.map(item=>{
      const result=item.result||{};
      const summary=result.summary?'<p>'+escapeHtml(result.summary)+'</p>':"";
      const files=Array.isArray(result.artifact_paths)&&result.artifact_paths.length
        ?'<div class="studio-artifacts">Artifacts: '+result.artifact_paths.map(escapeHtml).join(" · ")+'</div>':"";
      const error=item.error?'<p>Needs attention: '+escapeHtml(item.error)+'</p>':"";
      const id=item.task_id?'<p>Task '+escapeHtml(item.task_id)+'</p>':"";
      return '<article class="studio-status"><div class="studio-status-top"><h3>'+escapeHtml(item.studio)+'</h3><span class="status '+statusClass(item.status)+'">'+escapeHtml(item.status.replace("_"," "))+'</span></div>'+id+summary+files+error+'</article>';
    }).join("");
  }catch(error){
    setNotice("#workforce-notice","Workforce status unavailable: "+error.message,true);
  }
}
async function seedWorkforce(studio){
  if(workforceBusy)return;
  workforceBusy=true;
  const buttons=[$("#launch-studio"),$("#launch-all-studios")];
  buttons.forEach(button=>button.disabled=true);
  setNotice("#workforce-notice",studio?"Queueing the "+studio+" studio…":"Queueing all ten studios…");
  try{
    const result=await api("/v1/workforce/seed",{
      method:"POST",
      body:JSON.stringify(studio?{studio}:{}),
    });
    setNotice("#workforce-notice",
      "Queued "+result.scheduled_studio_tasks+" studio task(s). The local worker will process them sequentially.");
    await refresh();
  }catch(error){
    setNotice("#workforce-notice",error.message,true);
  }finally{
    workforceBusy=false;
    buttons.forEach(button=>button.disabled=false);
  }
}
$("#launch-studio").addEventListener("click",()=>seedWorkforce($("#studio-select").value));
$("#launch-all-studios").addEventListener("click",()=>seedWorkforce(null));
$("#refresh-workforce").addEventListener("click",refreshWorkforce);
