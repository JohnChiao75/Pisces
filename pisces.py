import datetime
import threading
from typing import Optional, TextIO


class App:
    """日志应用，管理全局文件输出和角色生命周期。"""

    def __init__(self, file: Optional[TextIO] = None):
        """
        初始化日志应用。
        :param file: 已打开的、以追加模式 ('a') 打开的文件对象。若为 None，则自动打开当前目录下的 log.psc。
        """
        if file is None:
            file = open('log.psc', 'a')
        self._file = file
        self._lock = threading.Lock()
        self._roles = set()

    def _write(self, message: str) -> None:
        """线程安全地将消息写入文件。"""
        with self._lock:
            self._file.write(message + '\n')
            self._file.flush()

    def _register_role(self, role: 'Role') -> None:
        with self._lock:
            self._roles.add(role)

    def _unregister_role(self, role: 'Role') -> None:
        with self._lock:
            self._roles.remove(role)

    def close(self) -> None:
        """关闭应用，必须保证所有角色已关闭。"""
        with self._lock:
            if self._roles:
                raise RuntimeError("Cannot close App while roles still exist. Call Role.close() first.")
            self._file.close()


class Role:
    """日志角色，代表一个具名的日志输出源。"""

    def __init__(self, app: App, name: str):
        """
        创建角色。
        :param app: 所属的 App 实例。
        :param name: 角色名称。
        """
        self._app = app
        self._name = name
        self._closed = False
        self._app._register_role(self)

    def _log(self, level: str, msg: str, throw: bool = False) -> None:
        """底层日志方法，构造并写入消息。"""
        if self._closed:
            raise RuntimeError("Role is already closed")

        timestamp = datetime.datetime.now().isoformat()

        if level == 'info':
            line = f"{timestamp} {self._name}: {msg}"
        elif level == 'warn':
            line = f"[WARN] {timestamp} {self._name}: {msg}"
        elif level == 'error':
            line = f"[ERROR] {timestamp} {self._name}: {msg}"
        elif level == 'fetal':
            line = f"[FETAL] {timestamp} {self._name}: {msg}"
        elif level == 'debug':
            line = f"{timestamp} {self._name}'s Debugger: {msg}"
        elif level == 'trace':
            line = f"{timestamp} {self._name}'s Tracking: {msg}"
        else:
            raise ValueError(f"Unknown log level: {level}")

        self._app._write(line)
        if level == 'fetal' and throw:
            raise AssertionError(line)

    def info(self, msg: str) -> None:
        """记录 INFO 级别日志。"""
        self._log('info', msg)

    def warn(self, msg: str) -> None:
        """记录 WARN 级别日志。"""
        self._log('warn', msg)

    def error(self, msg: str) -> None:
        """记录 ERROR 级别日志。"""
        self._log('error', msg)

    def fetal(self, msg: str, throw: bool = False) -> None:
        """记录 FETAL 级别日志，若 throw 为 True 则抛出 AssertionError。"""
        self._log('fetal', msg, throw=throw)

    def debug(self, msg: str) -> None:
        """记录 DEBUG 级别日志。"""
        self._log('debug', msg)

    def trace(self, msg: str) -> None:
        """记录 TRACE 级别日志。"""
        self._log('trace', msg)

    def close(self) -> None:
        """关闭角色，从应用中注销。"""
        if self._closed:
            return
        self._closed = True
        self._app._unregister_role(self)
