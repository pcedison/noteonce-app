// 在 Mac 上用內建模型考同一份題庫。用法：exam <engine 資料夾> <bank 資料夾> <輸出 json> [dev|sealed|all] [題數]
// 結果只代表這台 Mac，不能當成 iPhone 的成績。
import Foundation
import JavaScriptCore

let args = CommandLine.arguments
print(Mind.status())
if args.count < 4 { exit(0) }
let engine = URL(fileURLWithPath: args[1]), bank = URL(fileURLWithPath: args[2]), target = URL(fileURLWithPath: args[3])
let part = args.count > 4 ? args[4] : "all", most = args.count > 5 ? Int(args[5]) ?? 9999 : 9999
guard Mind.status().contains("\"ready\"") else { print("這台 Mac 現在不能用內建模型，沒有考。"); exit(2) }
let js = JSContext()!
js.exceptionHandler = { _, e in print("JS:", e?.toString() ?? ""); exit(1) }
let run: @convention(block) (String, JSValue, JSValue) -> Void = { input, ok, no in
  Task { @MainActor in
    do { let r = try await Mind.run(input); ok.call(withArguments: [r]) }
    catch { no.call(withArguments: [String(String(describing: error).prefix(200))]) }
  }
}
let say: @convention(block) (String) -> Void = { print($0); fflush(stdout) }
let clock: @convention(block) () -> Double = { Date().timeIntervalSince1970 * 1000 }
let finish: @convention(block) (String) -> Void = { text in
  try! text.write(to: target, atomically: true, encoding: .utf8)
  print("完整結果：" + target.lastPathComponent)
  exit(0)
}
js.setObject(run, forKeyedSubscript: "nativeRun" as NSString)
js.setObject(say, forKeyedSubscript: "say" as NSString)
js.setObject(clock, forKeyedSubscript: "clock" as NSString)
js.setObject(finish, forKeyedSubscript: "finish" as NSString)
for f in ["dates.js", "find.js", "remind.js", "make.js"] { js.evaluateScript(try! String(contentsOf: engine.appendingPathComponent(f), encoding: .utf8)) }
js.evaluateScript(try! String(contentsOf: bank.appendingPathComponent("index.js"), encoding: .utf8))
var files: [String: String] = [:]
for n in ["notes.hant", "notes.hans", "notes.en", "questions.hant", "questions.hans", "questions.en", "reading", "make.hant", "make.hans", "make.en"] {
  files[n] = try! String(contentsOf: bank.appendingPathComponent(n + ".txt"), encoding: .utf8)
}
js.setObject(files, forKeyedSubscript: "files" as NSString)
js.setObject(Mind.status(), forKeyedSubscript: "where" as NSString)
js.evaluateScript("""
(async()=>{
 const A=NoteAI,bank=A.bank(files),model={run:x=>new Promise((ok,no)=>nativeRun(JSON.stringify(x),s=>ok(JSON.parse(s)),e=>no(Error(e))))};
 const part='\(part)',most=\(most);let used=0;
 const r=await A.exam(bank,model,{clock,pick:q=>(part==='all'||q.sealed===(part==='sealed'))&&used++<most,onStep:(i,n,rows)=>{if(i%10===0||i===n)say('找記事 '+i+'/'+n+'，答對 '+rows.filter(x=>x.right).length)}});
 const base=await A.exam(bank,null,{clock,pick:q=>r.rows.some(x=>x.id===q.id)});
 const reading=part==='sealed'?null:await A.readingExam(bank,model,{onStep:(i,n)=>say('讀記事 '+i+'/'+n)});
 let few=0;const mine=q=>(part==='all'||q.sealed===(part==='sealed'))&&few++<most;
 const make=await A.makeExam(bank,model,{clock,pick:mine,onStep:(i,n,rows)=>{if(i%10===0||i===n)say('一句話建立提醒 '+i+'/'+n+'，對 '+rows.filter(x=>x.right).length)}});
 const made=new Set(make.rows.map(x=>x.id)),make0=await A.makeExam(bank,null,{clock,pick:q=>made.has(q.id)});
 const s=r.summary.all;
 say('答對 '+s.right+'/'+s.total+'，不用 AI 時 '+base.summary.all.right+'/'+s.total+'。封存題 '+r.summary.sealed.right+'/'+r.summary.sealed.total+'。中位 '+Math.round(r.summary.half)+' 毫秒');
 if(reading)say('讀記事 '+reading.read+'/'+reading.total+'：會重複 '+reading.again+'，會有損失 '+reading.loss+'，答應誰 '+reading.who);
 say('一句話建立提醒 '+make.summary.all.right+'/'+make.summary.all.total+'，不用 AI 時 '+make0.summary.all.right+'/'+make.summary.all.total+'。不該提議的沒有亂提議 '+make.summary.quiet.right+'/'+make.summary.quiet.total);
 finish(JSON.stringify({where:JSON.parse(this.where),find:r,baseline:base.summary,reading,make,makeBaseline:make0.summary},null,1));
})().catch(e=>{say('失敗 '+e);finish('{}')});
""")
RunLoop.main.run()
