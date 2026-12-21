"""Offline synthetic workload. Timings are desktop samples, never phone results."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import tempfile
import time

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "index.html"


def launch(engine, profile):
    context = engine.launch_persistent_context(profile, offline=True, timezone_id="Asia/Taipei")
    page = context.pages[0]
    page.clock.set_fixed_time("2026-12-17T01:41:00Z")
    page.goto(SOURCE.as_uri())
    assert page.evaluate("window.noteOnceReady")
    return context, page


def measure(engine, size, profile):
    ctx, page = launch(engine, profile)
    try:
        assert page.evaluate("""async size=>{
          uid=size+1;
          for(let i=0;i<size;i++){
            const day=addDaysKey('2026-12-17',-(i%1095));
            (store[day]??=[]).push({id:i+1,text:'茶樣 '+i,done:false});
          }
          return await commitChange();
        }""", size)
        samples, heaps = [], []
        session = ctx.new_cdp_session(page)
        for _ in range(20):
            elapsed = page.evaluate("""async ()=>{
              const note=store['2026-12-17'][0];
              note.done=!note.done;
              const start=performance.now();
              if(!await commitChange()) throw Error('write rejected');
              return performance.now()-start;
            }""")
            samples.append(elapsed)
            heaps.append(session.send("Runtime.getHeapUsage")["usedSize"])
        expected = page.evaluate("baseline")
        assert page.evaluate("Object.values(store).flat().length") == size
        assert page.evaluate("""async ()=>{
          const records=(await slotOperation(false,t=>t.getAll())).result;
          return records.some(x=>x.kind==='mutation'&&x.phase==='committed'&&x.proposed===baseline);
        }""")
    finally:
        ctx.close()
    start = time.perf_counter()
    ctx, page = launch(engine, profile)
    try:
        cold = (time.perf_counter()-start)*1000
        assert page.evaluate("baseline") == expected
        return dict(rows=size, samples_ms=samples, p50_ms=statistics.median(samples),
                    p95_ms=sorted(samples)[math.ceil(.95*len(samples))-1],
                    browser_start_to_ready_ms=round(cold, 1), snapshot_utf8_bytes=len(expected.encode()),
                    max_post_commit_js_heap_bytes=max(heaps), cold_exact=True)
    finally:
        ctx.close()


if __name__ == "__main__":
    with sync_playwright() as pl:
        print(json.dumps(dict(html_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                              scope="Chromium desktop, short synthetic notes, clean process restart")))
        for n in (1000, 10000, 50000):
            with tempfile.TemporaryDirectory(prefix="noteonce-scale-") as folder:
                print(json.dumps(measure(pl.chromium, n, folder)), flush=True)
