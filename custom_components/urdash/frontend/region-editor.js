import { el } from "./dashboard.js";

export function regionPrompt(panel, submit) {
  const root=el("div"), toggle=panel.button("AI 微調這個區塊",open);
  root.className="region-prompt";
  toggle.className="region-open";
  const form=el("div"), title=el("strong"), scope=el("span");
  const input=el("textarea");
  input.rows=2;
  input.maxLength=4000;
  input.setAttribute("aria-label","區塊修改提示");
  const status=el("div");
  status.className="region-status";
  status.setAttribute("role","status");
  const send=panel.button("套用至預覽",()=>submit(input.value.trim()));
  send.className="primary";
  const back=panel.button("返回手動調整",()=>{close();toggle.focus();});
  const actions=el("div");
  actions.append(back,send);
  form.append(title,scope,input,actions,el("small","能辨識的結構調整在本機完成，其餘只送出提示與選取區的設計資訊。已保護欄位與裝置綁定會保留。"));
  root.append(toggle,form,status);
  let active;
  const prompts=new Map();
  function open() {
    form.hidden=false;
    toggle.hidden=true;
    input.value=prompts.get(active)??"";
    send.disabled=!input.value.trim();
    input.focus();
  }
  function close() {
    form.hidden=true;
    toggle.hidden=false;
    status.textContent="";
    delete root.dataset.error;
  }
  input.oninput=()=>{
    status.textContent="";
    delete root.dataset.error;
    prompts.set(active,input.value);
    send.disabled=!input.value.trim();
  };
  input.onkeydown=event=>{
    if (!event.isComposing && (event.ctrlKey || event.metaKey) && event.key==="Enter") {
      event.preventDefault();
      send.click();
    }
  };
  return {
    root,
    get dirty() { return [...prompts.values()].some(text => text.trim()); },
    reset(key,label,hint) {
      active=key;
      close();
      title.textContent="只修改選取區";
      scope.textContent=label;
      input.placeholder=hint;
    },
    busy(working){
      root.setAttribute("aria-busy",String(working));
      input.disabled=send.disabled=back.disabled=working;
      if (working) {
        delete root.dataset.error;
        status.textContent="AI 正在調整選取區，完成後會檢查範圍…";
      }
    },
    result(text,failed=false){
      root.dataset.error=String(failed);
      status.textContent=text;
      if (!failed) prompts.delete(active);
      (failed ? input : toggle).focus({preventScroll:true});
    },
  };
}
