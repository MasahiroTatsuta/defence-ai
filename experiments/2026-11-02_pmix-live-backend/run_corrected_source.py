"""496の回収済みInput探索失敗を修正した版を起動し、全旧版を監視。"""
import json
import source_input_dispatcher
import run_source
try:
 source_input_dispatcher.start_corrected()
except Exception as exc:
 print(json.dumps({'status':'attention_required','reason_type':type(exc).__name__,'stage':'corrected_source_start'}),flush=True)
finally:
 run_source.main()
