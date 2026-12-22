"""Запуск сценария с печатью пика памяти процесса: mem.py <сценарий> <аргументы…>"""
import resource, runpy, sys, atexit
atexit.register(lambda: print("PEAK %.2f ГБ" % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6), flush=True))
sys.argv = sys.argv[1:]; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(sys.argv[0]))); runpy.run_path(sys.argv[0], run_name="__main__")
