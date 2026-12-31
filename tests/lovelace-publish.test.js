import {test} from "node:test";
import assert from "node:assert/strict";
import {checkedSave, planInsertion, requireStorage} from "../custom_components/urdash/frontend/lovelace-publish.js";

const project = "b".repeat(32);
const card = {type:"custom:urdash-dashboard", project};
const config = {
  title:"既有", theme:"dark", views:[
    {title:"燈光", cards:[{type:"tile",entity:"light.home"}]},
    {path:"urdash-bbbbbbbb", type:"sections", sections:[{type:"grid",cards:[]}]},
    {type:"sidebar", badges:["sun.sun"]},
  ],
};

test("append without rewriting unrelated settings in masonry, sidebar and sections",()=>{
  for (const index of [0,1,2]) {
    const expected=structuredClone(config);
    const view = expected.views[index];
    if (index===1) view.sections.push({type:"grid",cards:[card]});
    else (view.cards??=[]).push(card);
    const saved=planInsertion(config,project,index);
    assert.deepEqual(saved,expected);
    assert.throws(()=>planInsertion(saved,project,index),/重複/);
  }
  assert.equal(config.views[0].cards.length,1);
  assert.equal(config.views[1].sections.length,1);
  const next=planInsertion(config,project,"new"," 新客廳 ");
  assert.deepEqual(next.views.at(-1),{title:"新客廳",type:"masonry",path:"urdash-bbbbbbbb-2",cards:[card]});
  assert.throws(()=>planInsertion(config,project,"new","燈光"),/同名/);
  assert.throws(()=>planInsertion(config,project,"new","  "),/名稱/);
});

test("block nested duplicates, incompatible views, generated and malformed dashboards",()=>{
  const nested={type:"vertical-stack",cards:[{type:"conditional",card}]};
  assert.throws(()=>planInsertion({views:[{cards:[nested]}]},project,0),/重複/);
  for (const view of [{panel:true},{type:"panel"},{type:"custom:layout"},{strategy:{}},{cards:"broken"}])
    assert.throws(()=>planInsertion({views:[view]},project,0));
  for(const bad of [null,{strategy:{},views:[]},{views:[null]},{views:[],amount:2**55}])
    assert.throws(()=>requireStorage(bad));
});

function mock(){
  const calls=[];
  const ha={
    user:{is_admin:true},panels:{lovelace:{component_name:"lovelace",config:{mode:"storage"}}},
    stored:config, calls, async callWS(command){
      calls.push(command.type);
      assert.equal(command.url_path,null);
      if(command.type==="lovelace/config/save"){
        if(ha.fail)throw ha.fail;
        if(!ha.drop)ha.stored=command.config;
      } else return ha.stored;
    },
  };
  return ha;
}
test("default dashboard, guarded save and exact undo, conflict never rolls over another change",async()=>{
  const ha=mock();
  const next=planInsertion(config,project,0);
  await checkedSave(ha,null,config,next);
  assert.deepEqual(ha.calls,["lovelace/config","lovelace/config/save","lovelace/config"]);
  await checkedSave(ha,null,next,config);
  assert.deepEqual(ha.stored,config);
  ha.stored={...next,title:"另一位管理員"};
  await assert.rejects(checkedSave(ha,null,next,config),/已被修改/);
  await assert.rejects(checkedSave(ha,null,config,next),/已被修改/);
  assert.equal(ha.stored.title,"另一位管理員");
  assert.equal(ha.calls.filter(c=>c.endsWith("/save")).length,2);
});
test("admin and storage gates; ambiguous write errors and mismatched read-back never trigger extra writes",async()=>{
  const ha=mock(), next=planInsertion(config,project,1);
  const send=()=>checkedSave(ha,null,config,next);
  ha.user.is_admin=false;
  await assert.rejects(send(),/管理員/);
  ha.user.is_admin=true;
  ha.panels.lovelace.config.mode="yaml";
  await assert.rejects(send(),/YAML/);
  assert.deepEqual(ha.calls,[]);
  ha.panels.lovelace.config.mode="storage";
  ha.fail={code:"unauthorized"};
  await assert.rejects(send(),/管理員/);
  ha.fail=new Error("timeout");
  await assert.rejects(send(),/未確認/);
  ha.fail=null;
  ha.drop=true;
  await assert.rejects(send(),/無法核對/);
  assert.equal(ha.calls.filter(c=>c.endsWith("/save")).length,3);
  assert.deepEqual(ha.stored,config);
});
