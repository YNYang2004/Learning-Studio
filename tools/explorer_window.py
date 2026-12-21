"""Activate the Explorer window for the requested course on Windows."""
import os
import time


def reveal(folder):
    import pythoncom
    import win32com.client
    import win32gui
    import win32api
    import win32process

    def find(shell):
        for window in shell.Windows():
            try:
                if os.path.basename(window.FullName).lower() != 'explorer.exe':
                    continue
                path = window.Document.Folder.Self.Path
                if os.path.normcase(os.path.normpath(path)) == os.path.normcase(str(folder)):
                    return int(window.HWND)
            except (pythoncom.com_error, AttributeError):
                continue

    def activate(hwnd):
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, 9)  # SW_RESTORE
        foreground = win32gui.GetForegroundWindow()
        if foreground == hwnd:
            return
        thread = win32api.GetCurrentThreadId()
        other = win32process.GetWindowThreadProcessId(foreground)[0] if foreground else thread
        attached = False
        try:
            if thread != other:
                win32process.AttachThreadInput(thread, other, True)
                attached = True
            win32gui.BringWindowToTop(hwnd)
            win32gui.SetForegroundWindow(hwnd)
        finally:
            if attached:
                win32process.AttachThreadInput(thread, other, False)

    pythoncom.CoInitialize()
    try:
        shell = win32com.client.Dispatch('Shell.Application')
        if not find(shell):
            os.startfile(str(folder), 'explore')
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            hwnd = find(shell)
            if hwnd:
                try:
                    activate(hwnd)
                    time.sleep(.06)
                    if win32gui.GetForegroundWindow() == hwnd and not win32gui.IsIconic(hwnd):
                        return hwnd
                except win32gui.error:
                    pass
            time.sleep(.1)
        raise ValueError('未能将当前目录切到前台，请从任务栏查看资源管理器')
    finally:
        pythoncom.CoUninitialize()
