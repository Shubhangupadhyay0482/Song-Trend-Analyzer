import importlib.util, sys, traceback, pathlib, glob

# Helper to run a test file by importing and executing functions starting with test_

def run_test_file(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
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
    return failed, len(functions)

project_root = pathlib.Path(__file__).parent.parent
test_files = list(project_root.rglob('tests/test_*.py'))
TOTAL = 0
FAILED = 0
for tf in test_files:
    f, total = run_test_file(tf)
    TOTAL += total
    FAILED += f
print(f"\nTotal tests: {TOTAL}, failures: {FAILED}")
if FAILED:
    sys.exit(1)
else:
    sys.exit(0)
