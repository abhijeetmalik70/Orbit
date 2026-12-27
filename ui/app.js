const $ = id => document.getElementById(id);
const paths = {
  home:'M3 10 12 3 21 10V21H15V14H9V21H3Z',
  chat:'M4 4H20V17H10L4 21Z',
  task:'M20 12V20H4V4H15 M9 10L12 13 21 4',
  note:'M4 3H20V15L14 21H4Z M14 21V15H20 M8 8H16 M8 12H12',
  memory:'M12 2 22 7 12 12 2 7Z M2 12 12 17 22 12 M2 17 12 22 22 17',
  gear:'M10 3V2H14V4L17 6 19 5 22 9 20 11V13L22 15 19 19 17 18 14 20V22H10V20L7 18 5 19 2 15 4 13V11L2 9 5 5 7 6 10 4Z M15.5 12A3.5 3.5 0 1 1 8.5 12 3.5 3.5 0 1 1 15.5 12Z',
  help:'M22 12A10 10 0 1 1 2 12 10 10 0 1 1 22 12 M9 9A3 3 0 1 1 14 11Q12 12 12 14 M12 17h.1',
  up:'M12 20V4 M5 11 12 4 19 11', down:'M6 9 12 15 18 9', next:'M5 12H19 M13 6 19 12 13 18',
  plus:'M4 12H20 M12 4V20',close:'M5 5 19 19 M19 5 5 19',
  plan:'M4 5H20V21H4Z M4 10H20 M8 3V7 M16 3V7 M8 15H11',
  check:'M22 12A10 10 0 1 1 2 12 10 10 0 1 1 22 12 M7 12 11 16 17 9',
  circle:'M22 12A10 10 0 1 1 2 12 10 10 0 1 1 22 12'
};
const icon=(name,size=18)=>`<svg width="${size}" height="${size}" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
const escapeHTML = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const labels = {home:'Home',chat:'Chat',task:'Tasks',note:'Notes',memory:'Memory'};
const singular = {task:'task',note:'note',memory:'memory'};
let state, view='home', busy=false, timer;
const modal=$('dialog');
async function api(path, data) {
  const res=await fetch('/api'+path, data ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)} : {});
  const result=await res.json();
  if(!res.ok) throw Error(result.error||'Start Orbit again and refresh this tab.');
  return result;
}
function notify(text){
  if(modal.open) { $('error').textContent=text; return; }
  $('status').textContent=text;
  $('status').hidden=false;
  clearTimeout(timer);
  timer=setTimeout(()=>$('status').hidden=true,5500);
}
function row(item,short=false){
  const task=item.kind==='task';
  return `<div class="item ${short?'':'card'}">
    ${task?`<button data-toggle="${item.id}" aria-label="${item.done?'Reopen':'Complete'} task" class="t-task">${icon(item.done?'check':'circle',19)}</button>`:''}
    <button class="body" data-edit="${item.id}"><span class="${short?'preview ':''}${item.done?'done':''}">${escapeHTML(item.body)}</span>
    ${item.due?`<small class="${item.due<state.today&&!item.done?'late':''}">${item.due===state.today?'Today':item.due}</small>`:''}</button>
    </div>`;
}
function panel(kind,title,empty,action){
  const rows=state.items.filter(x=>x.kind===kind&&!x.done).slice(0,3);
  return `<section class="panel"><div class="row"><h2><span class="t-${kind}">${icon(kind,20)}</span>${title}</h2>
  <button class="small" data-view="${kind}">View all ${icon('next',15)}</button></div>
  ${rows.length?rows.map(r=>row(r,true)).join(''):`<p class="empty">${empty}</p>`}
  <button data-new="${kind}" class="link">${icon('plus',16)}${action}</button></section>`;
}
function renderList(){
  const q=$('search').value.toLowerCase();
  const matches=state.items.filter(x=>x.kind===view&&x.body.toLowerCase().includes(q));
  $('list').innerHTML=matches.map(r=>row(r)).join('')||
    `<p class="empty">${q?'No matches.':'Your saved items will appear here.'}</p>`;
}
function render(){
  const home=view==='home', chatting=view==='chat';
  $('nav').innerHTML=Object.entries(labels).map(([id,label])=>
    `<button data-view="${id}" class="${view===id?'active':''}">${icon(id,16)}${label}</button>`).join('');
  $('avatar').textContent=state.settings.name[0].toUpperCase();
  const hour=new Date().getHours();
  $('greeting').innerHTML=`Good ${hour<12?'morning':hour<18?'afternoon':'evening'}, <span>${escapeHTML(state.settings.name.split(' ')[0])}.</span>`;
  $('mode').innerHTML=escapeHTML(state.settings.model||'Local commands')+' '+icon('down',14);
  $('prompt').placeholder=state.settings.model?'Ask Orbit anything...':'Try “Remember that I prefer evening workouts”';
  $('hero').hidden=$('panels').hidden=!home;
  $('ask').hidden=!(home||chatting);
  $('thread').hidden=!chatting;
  $('library').hidden=home||chatting;
  if(home){
    $('panels').innerHTML=panel('task','Open tasks','Your task list is clear.','Add task')+
                            panel('note','Recent notes','Save an idea, link or thought here.','New note');
  } else if(chatting) {
    $('thread').innerHTML=`<div class="row"><h1>Chat</h1><button class="small" data-act="clear">Clear history</button></div>
    <div id="chatlog" aria-live="polite">${state.messages.map(m=>`<div class="message ${m.role}">${m.role==='assistant'?`<small>Orbit · ${m.source}</small>`:''}${escapeHTML(m.body)}</div>`).join('')||
      '<p class="muted">Try “Plan my day” or type “help” to explore commands.</p>'}</div>`;
    $('chatlog').scrollTop=$('chatlog').scrollHeight;
  } else {
    const q=$('library').dataset.kind===view?$('search')?.value||'':'';
    $('library').dataset.kind=view;
    $('library').innerHTML=`<div class="row"><h1>${labels[view]}</h1>
    <button data-new="${view}" class="primary">${icon('plus')}Add ${singular[view]}</button></div>
    <input type="search" aria-label="Search" id="search" placeholder="Search ${labels[view].toLowerCase()}..." value="${escapeHTML(q)}">
    <div id="list"></div>`;
    $('search').oninput=renderList;
    renderList();
  }
}
function dialog(title,content,submit,handler,extra=''){
  modal.innerHTML=`<form id="edit"><div class="row"><h2>${title}</h2><button type="button" aria-label="Close" data-act="close">${icon('close')}</button></div>
    ${content}<div id="error" class="error" role="alert"></div><div class="row actions">${extra||'<span></span>'}<button type="submit" class="primary">${submit}</button></div></form>`;
  $('edit').onsubmit=event=>{event.preventDefault();handler(Object.fromEntries(new FormData(event.target)));};
  if(!modal.open)modal.showModal();
  modal.querySelector('[autofocus]')?.focus();
}
function edit(kind,item){
  dialog((item?'Edit ':'New ')+singular[kind],
    `<label>${kind==='task'?'What needs doing?':kind==='note'?'Your note':'What should Orbit remember?'}
    <textarea name="body" maxlength="10000" required autofocus>${escapeHTML(item?.body||'')}</textarea></label>
    ${kind==='task'?`<label>Due date (optional)<input type="date" name="due" value="${item?.due||''}"></label><small>Dates appear in your plan. No notifications are sent.</small>`:''}`,
    'Save',data=>mutate({action:'save',kind,id:item?.id,...data}),
    item?`<button type="button" class="danger" data-delete="${item.id}">Delete</button>`:'');
}
async function configure(){
  dialog('Settings',`<label>Your name<input name="name" required maxlength="50" value="${escapeHTML(state.settings.name)}"></label>
    <label>Assistant mode<select name="model" id="models"><option value="">Local commands</option></select></label>
    <p id="found">Checking Ollama…</p>
    <button type="button" data-act="settings" class="outline">Refresh models</button>
    <p>AI chat includes recent messages and selected notes, tasks and memories. Choose a locally installed chat model.</p>
    <small>Data stays in your Orbit database on this computer. Deleting an item leaves any chat copies until you clear history.</small>`,
    'Save settings',data=>mutate({action:'settings',...data}));
  const select=$('models'), current=state.settings.model;
  if(current) select.add(new Option(current,current,true,true));
  try{
    const options=await api('/models');
    if(select!==$('models'))return;
    options.filter(m=>m!==current).forEach(m=>select.add(new Option(m,m)));
    $('found').innerHTML=options.length?'Choose a model above for AI chat.':
      'For AI chat, install and open Ollama, then run this in Terminal and refresh models.<br><br><code>ollama pull qwen2.5:1.5b</code>';
  }catch(e){notify(e.message);}
}
async function mutate(payload){
  if(busy)return;
  busy=true;
  const chat=payload.action==='chat';
  $('send').disabled=true;
  if(chat){
    view='chat';render();
    const log=$('chatlog');
    log.insertAdjacentHTML('beforeend',`<div class="message user">${escapeHTML(payload.text)}</div><p class="muted">Thinking…</p>`);
    log.scrollTop=log.scrollHeight;
    $('prompt').readOnly=true;
    $('prompt').value='';
    window.scrollTo(0,0);
  }
  try{
    state=await api('',payload);
    modal.close();
    if(chat)$('prompt').style.height='';
  }catch(e){
    if(chat)$('prompt').value=payload.text;
    notify(e.message);
  }finally{
    busy=false;
    $('send').disabled=false;
    $('prompt').readOnly=false;
    render();
  }
}
function send(text){
  if(text.trim())mutate({action:'chat',text:text.trim()});
}
function start(){
  $('gear').innerHTML=icon('gear',21);
  $('tips').innerHTML=icon('help',19);
  $('send').innerHTML=icon('up',22);
  $('chips').innerHTML=[['plan','Plan my day'],['task','Add a task'],['note','Take a note'],['memory','Remember this']]
    .map(([id,name])=>`<button ${id==='plan'?'data-act="plan"':'data-new="'+id+'"'}>${icon(id,16)}${name}</button>`).join('');
  $('composer').onsubmit=event=>{event.preventDefault();send($('prompt').value);};
  $('prompt').onkeydown=event=>{
    if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();send(event.target.value);}
  };
  $('prompt').oninput=event=>{
    event.target.style.height='auto';
    event.target.style.height=Math.max(54,event.target.scrollHeight)+'px';
  };
  document.addEventListener('click',event=>{
    const button=event.target.closest('button');
    if(!button||!state)return;
    const d=button.dataset;
    if(d.act==='close')return modal.close();
    if(busy){notify('Please wait for Orbit’s reply.');return;}
    if(d.view){view=d.view;render();window.scrollTo(0,0);return;}
    if(d.new)return edit(d.new);
    if(d.edit){const item=state.items.find(i=>i.id===+d.edit);return edit(item.kind,item);}
    if(d.toggle)return mutate({action:'toggle',id:+d.toggle});
    if(d.delete)return dialog('Delete item?','<p>This removes the item from your workspace. Chat history is kept separately.</p>','Delete',()=>mutate({action:'delete',id:+d.delete}));
    if(d.act==='plan')return send('Plan my day');
    if(d.act==='settings')return configure();
    if(d.act==='clear')return dialog('Clear chat history?','<p>All messages will be deleted. Your tasks, notes and memories will stay.</p>','Clear history',()=>mutate({action:'clear'}));
    if(d.act==='help')return dialog('Command guide','<p>Task: Finish my slides tomorrow<br>Note: Compare two model architectures<br>Remember that I study in the evening<br>Plan my day<br>Show my tasks<br>Search for slides<br>What do you remember about me?</p><small>End a task with today, tomorrow or a date like 2027-01-15. Dates do not trigger notifications.</small>','Got it',()=>modal.close());
  });
  render();
}
api('/state').then(data=>{state=data;start();}).catch(()=>notify('Unable to open Orbit. Check the server and reload.'));
