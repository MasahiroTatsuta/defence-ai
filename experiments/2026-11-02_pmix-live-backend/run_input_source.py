"""小型Input版の初回POST後、旧版を含め同一監視へ接続。"""
import json
import source_input_dispatcher
import run_source
try:
 source_input_dispatcher.start()
except Exception as exc:
 print(json.dumps({'status':'attention_required','reason_type':type(exc).__name__,'stage':'input_source_start'}),flush=True)
finally:
 run_source.main()
