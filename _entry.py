"""
Entry point - imports and runs the Flask app (PyInstaller 用)
"""
import os
import sys
import threading
import webbrowser

if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
    DATA_DIR = os.path.join(os.path.dirname(sys.executable), "data")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = os.path.join(BASE_DIR, "data")

TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
os.makedirs(DATA_DIR, exist_ok=True)

# 导入 Flask 应用模块
from app import app as application


def _find_free_port(start=5000):
    """找一个可用端口"""
    import socket
    for port in range(start, start + 10):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(("127.0.0.1", port))
            s.close()
            return port
        except OSError:
            continue
    return start  # 都占用了就放弃，让 Flask 自己报错


if __name__ == "__main__":
    # 确保模板路径
    application.template_folder = TEMPLATE_DIR

    PORT = _find_free_port(5000)

    # ── 启动日志 ──
    print()
    print("=" * 56)
    print("       个人财务管理系统")
    print("=" * 56)
    print("  [OK] 模块加载完成")
    print("  [..] 正在启动服务...")
    print()
    print("  访问地址: http://127.0.0.1:%d" % PORT)
    print("  数据目录: %s" % DATA_DIR)
    print("  关闭方式: 按 Ctrl+C 停止")
    print("=" * 56)
    print()

    # 延迟打开浏览器（确保服务已就绪）
    def _open_browser():
        import time
        time.sleep(2.0)
        url = f"http://127.0.0.1:{PORT}"
        try:
            webbrowser.open(url)
        except Exception:
            pass  # 浏览器打开失败不影响使用

    if getattr(sys, 'frozen', False):
        threading.Thread(target=_open_browser, daemon=True).start()

    try:
        application.run(
            host="127.0.0.1",
            port=PORT,
            debug=False,
            use_reloader=False
        )
    except OSError as e:
        print(f"\n[ERROR] 启动失败: {e}")
        print(f"   请检查端口 {PORT} 是否被占用，或关闭其他程序后重试")
        input("\n按回车键退出...")
    except KeyboardInterrupt:
        print("\n\n[OK] 已安全停止")
