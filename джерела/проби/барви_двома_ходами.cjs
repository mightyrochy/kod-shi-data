/* #7882. Справжній вибір екрана та ядро на профілях #7849. Без мережі, сторінку не перемальовуємо. */
const test=require('node:test'), assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm');
const {spawn}=require('node:child_process'), {createInterface}=require('node:readline');
const dir=path.join(__dirname,'..');

test('Сім пар двома ходами для обох статей, дотиком і словом',async t=>{
  const core=spawn(process.env.PYTHON || 'python3',['-Bu','-c',`
import json,sys,екран_палітри as е
from ядро.тести.тест_названі_ролі import ПАРИ, профіль, ТЕМНА
люди = [dict(профіль(ТЕМНА)["колір"], sex=sex) for sex in ("woman","man")]
print(json.dumps([ПАРИ, [[п, json.loads(е.палітри(п))["готові"]] for п in люди], е._чипи()]))
for рядок in sys.stdin:
    print(е.барва_набору(рядок))
`],{cwd:dir,stdio:['pipe','pipe','inherit']});
  t.after(()=>core.stdin.end());
  const lines=createInterface({input:core.stdout})[Symbol.asyncIterator]();
  const read=async()=>JSON.parse((await lines.next()).value);
  const [pairs,people,swatches]=await read();
  let checks=0;
  for(const [person,sets] of people){
    assert.ok(sets.length);
    const виклики=[];
    const empty=()=>{};
    const w=vm.createContext({
      режимЕкрана:()=>'палітра', ГАМИ:[], ДОВІДНИК:{показ:{назви_наборів:{},СІМ_Ї_ПОРЯДОК:[],КОДИ_ЯДРА_П:{схема:{}}}},
      ПАЛІТРА:{основи:swatches}, ВИБІР:{}, розмоваЯдраП:()=>'та сама', ситуаціяЯдраП:()=>({}), картаСценаріюЯдраП:()=>({без_відтінків:[]}),
      словоПалітри:empty, змінаПалітриП:empty, показатиПалітру:empty, правкаЯдромП:empty,
      містП:async (дія,дані)=>{
        assert.equal(дія,'барва_набору');
        виклики.push(дані);
        core.stdin.write(JSON.stringify(дані)+'\n');
        return read();
      }
    });
    vm.runInContext(fs.readFileSync(path.join(dir,'показ/палітра.js'),'utf8'),w);
    Object.assign(w,{вхідПалітри:()=>person, ключСтилісткиП:()=>JSON.stringify(w.ВИБІР),
      поточнаПалітраП:()=>w.ВИБІР.готова});
    const почати=(набір,хто='stylist')=>{
      w.ВИБІР={};
      w.записатиГотовуП(набір,хто,w.ПАЛІТРА);
    };
    const крок=async (роль,код,хто)=>{
      if(хто==='conversation')return w.обратиПалітруП({[роль]:код});
      if(роль==='base')return w.обратиОсновуПалітриП(код,'her',swatches.кольори.find(к=>к.ключ===код)?.гама);
      return w.назватиБарвуП('акцент',код,'her');
    };
    for(const набір of sets)for(const [base,accent] of pairs){
      for(const перша of ['base','accent'])for(const хто of ['conversation','her']){
        почати(набір);
        const значення={base,accent}, друга=перша==='base'?'accent':'base';
        await крок(перша,значення[перша],хто);
        await крок(друга,значення[друга],хто);
        const в=w.ВИБІР;
        assert.deepEqual([в.вибір_кольору?.база,в.акцент,в.вибір_кольору?.обрала?.base,в.автори?.акцент],
          [base,accent,хто,хто],JSON.stringify([person.sex,набір.ід,перша,хто,base,accent]));
        checks++;
        почати(набір);
        await w.назватиБарвуП(перша==='base'?'основа':'акцент',значення[перша],'stylist');
        виклики.length=0;
        await крок(друга,значення[друга],хто);
        assert.ok(виклики.every(д=>!д.ролі),'Вибір стилістки вільний');
        assert.equal(друга==='base'?w.ВИБІР.вибір_кольору.база:w.ВИБІР.акцент,значення[друга]);
      }
    }
    почати(sets[0]);
    await крок('base','strong_blue','her');
    await крок('accent','vivid_yellow','conversation');
    await крок('accent','strong_pink','conversation');
    assert.deepEqual([w.ВИБІР.вибір_кольору.база,w.ВИБІР.акцент],['strong_blue','strong_pink']);
    await крок('base','stylist','conversation');
    assert.equal(w.ВИБІР.акцент,'strong_pink');
    assert.ok(!w.ВИБІР.вибір_кольору?.обрала?.base);
    почати(sets[0]);
    await w.обратиПалітруП({base:'strong_blue',accent:'vivid_yellow'});
    await крок('accent','stylist','conversation');
    assert.equal(w.ВИБІР.вибір_кольору.база,'strong_blue');
    assert.ok(!w.ВИБІР.акцент);
    for(const відмова of ['base','accent']){
      почати(sets[0]);
      const пара={base:'strong_blue',accent:'vivid_yellow'};
      w.картаСценаріюЯдраП=()=>({без_відтінків:[пара[відмова]]});
      const р=await w.обратиПалітруП(пара);
      assert.deepEqual([...р.не_обрано],[відмова]);
      assert.equal(відмова==='base'?w.ВИБІР.акцент:w.ВИБІР.вибір_кольору.база,відмова==='base'?пара.accent:пара.base);
      const пропуски=w.наслідокПалітриП(р).not_set;
      assert.equal(пропуски.length,1);
      assert.equal(пропуски[0].colour,w.записБарвиП(пара[відмова]).назва);
      assert.equal(пропуски[0].why,'ruled out today');
    }
  }
  t.diagnostic('Дві ролі збережено: '+checks);
});
