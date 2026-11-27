import importlib.util, sys, traceback, pathlib

test_path = pathlib.Path(r'c:\Users\Shubhang\Documents\Muisc trend analyzer\Song-Trend-Analyzer\tests\test_trend_analyzer.py')
spec = importlib.util.spec_from_file_location('test_trend_analyzer', test_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

functions = [getattr(module, name) for name in dir(module) if callable(getattr(module, name)) and name.startswith('test_')]
failed = 0
for func in functions:
    try:
        func()
        print(f"{func.__name__}: PASS")
    except AssertionError as e:
        failed += 1
        print(f"{func.__name__}: FAIL - AssertionError: {e}")
    except Exception as e:
        failed += 1
        print(f"{func.__name__}: FAIL - {type(e).__name__}: {e}\n{traceback.format_exc()}")

print(f"\nTotal: {len(functions)} tests, {failed} failures")
if failed:
    sys.exit(1)
else:
    sys.exit(0)
