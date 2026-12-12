"""The publish tool's window: pick a manuscript from desk/, preview it, register it, and watch each step."""

from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from .pipeline import (
    STEPS,
    DevServerState,
    Event,
    Outcome,
    StepError,
    list_manuscripts,
    preview_many,
    publish_many,
    stop_dev_server,
)

STATE_MARK = {"": "·", "running": "…", "ok": "✓", "failed": "✗", "skipped": "–"}
STEP_LABEL = {
    "preflight": "사전 점검",
    "validate": "원고 검사",
    "place": "배치",
    "build": "빌드",
    "commit": "커밋",
    "push": "push",
    "actions": "Actions",
    "live": "운영 확인",
}


class PublishWindow:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.events: queue.Queue[Event | Outcome | Exception | list[str]] = queue.Queue()
        self.busy = False
        self.last_log: Path | None = None
        self.dev_server = DevServerState()

        self.window = tk.Tk()
        self.window.title("desk 원고 등록")
        self.window.geometry("940x660")
        self.window.minsize(740, 500)
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)

        top = ttk.Frame(self.window, padding=12)
        top.pack(fill="both", expand=True)

        header = ttk.Frame(top)
        header.pack(fill="x")
        ttk.Label(header, text="desk/ 원고 (더블클릭: 미리보기, Ctrl/Shift+클릭: 다중 선택)", font=("", 11, "bold")).pack(
            side="left"
        )
        ttk.Button(header, text="새로고침", command=self.refresh).pack(side="right")
        ttk.Button(header, text="등록 가능 모두 선택", command=self.select_all_ready).pack(side="right", padx=(0, 8))

        columns = ("status", "note")
        self.tree = ttk.Treeview(top, columns=columns, height=9, selectmode="extended")
        self.tree.heading("#0", text="원고")
        self.tree.heading("status", text="상태")
        self.tree.heading("note", text="비고")
        self.tree.column("#0", width=360)
        self.tree.column("status", width=90, anchor="center")
        self.tree.column("note", width=440)
        self.tree.pack(fill="x", pady=(8, 8))
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<<TreeviewSelect>>", self.on_selection_change)

        buttons = ttk.Frame(top)
        buttons.pack(fill="x")
        self.preview_button = ttk.Button(buttons, text="미리보기", command=self.on_preview)
        self.preview_button.pack(side="left")
        self.publish_button = ttk.Button(buttons, text="등록", command=self.on_publish)
        self.publish_button.pack(side="left", padx=8)
        self.open_browser_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(buttons, text="완료 후 브라우저 열기", variable=self.open_browser_var).pack(side="left", padx=8)

        ttk.Button(buttons, text="로그 열기", command=self.open_log).pack(side="right")
        self.stop_server_button = ttk.Button(buttons, text="미리보기 서버 끄기", command=self.on_stop_server)
        self.stop_server_button.pack(side="right", padx=(0, 8))
        self.server_label = ttk.Label(buttons, text="미리보기 서버: 꺼짐")
        self.server_label.pack(side="right", padx=(0, 8))

        steps = ttk.Frame(top)
        steps.pack(fill="x", pady=(12, 4))
        self.step_labels: dict[str, ttk.Label] = {}
        for name in STEPS:
            label = ttk.Label(steps, text=f"{STATE_MARK['']} {STEP_LABEL[name]}", width=12)
            label.pack(side="left")
            self.step_labels[name] = label

        # Tk's default fixed font has no Hangul and falls back to a rough bitmap font on Windows.
        log_font = ("Malgun Gothic", 10) if os.name == "nt" else None
        self.log = tk.Text(top, height=14, wrap="word", state="disabled", font=log_font)
        self.log.pack(fill="both", expand=True)

        self.refresh()
        self.window.after(100, self.drain)

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        try:
            scan = list_manuscripts(self.root_dir)
        except Exception as error:  # The check script itself failed; show it instead of crashing.
            self.write(f"원고 목록을 읽지 못함: {error}")
            return
        for path in scan["included"]:
            self.tree.insert("", "end", iid=path, text=path, values=("등록 가능", ""))
        for entry in scan["registered"]:
            self.tree.insert(
                "",
                "end",
                iid=entry["path"],
                text=entry["path"],
                values=("등록됨", f"갱신 가능 → {entry['post']}"),
            )
        for entry in scan["excluded"]:
            self.tree.insert(
                "",
                "end",
                iid=entry["path"],
                text=entry["path"],
                values=("제외", "; ".join(entry["problems"])),
            )
        self.write(f"원고 {len(self.tree.get_children())}개를 읽음 ({scan['checkedAt']})")
        self.update_publish_label()

    def selected_manuscripts(self) -> list[str]:
        selection = list(self.tree.selection())
        if not selection:
            messagebox.showinfo("원고 선택", "목록에서 원고를 먼저 고르세요.")
            return []
        return selection

    def select_all_ready(self) -> None:
        ready = [item for item in self.tree.get_children() if self.tree.set(item, "status") == "등록 가능"]
        self.tree.selection_set(ready)
        self.update_publish_label()
        if not ready:
            messagebox.showinfo("선택", "새로 등록 가능한 원고가 없습니다.")

    def on_selection_change(self, _event: tk.Event) -> None:
        self.update_publish_label()

    def update_publish_label(self) -> None:
        count = len(self.tree.selection())
        self.publish_button.configure(text=f"등록 ({count}건)" if count > 1 else "등록")

    def on_double_click(self, event: tk.Event) -> None:
        item = self.tree.identify_row(event.y)
        if not item or self.busy:
            return
        self.tree.selection_set([item])
        self.update_publish_label()
        self.on_preview()

    def on_preview(self) -> None:
        manuscripts = self.selected_manuscripts()
        if not manuscripts or self.busy:
            return
        excluded = [f"{m}: {self.tree.set(m, 'note')}" for m in manuscripts if self.tree.set(m, "status") == "제외"]
        if excluded:
            messagebox.showwarning("미리볼 수 없음", "\n".join(excluded))
            return
        self.start(
            lambda: preview_many(
                self.root_dir,
                manuscripts,
                self.events.put,
                open_browser=True,
                server_state=self.dev_server,
            )
        )

    def on_stop_server(self) -> None:
        if self.busy:
            return
        stop_dev_server(self.root_dir, self.dev_server)
        self.server_label.configure(text="미리보기 서버: 꺼짐")
        self.write("로컬 미리보기 서버를 중지했습니다.")

    def on_close(self) -> None:
        stop_dev_server(self.root_dir, self.dev_server)
        self.window.destroy()

    def on_publish(self) -> None:
        manuscripts = self.selected_manuscripts()
        if not manuscripts or self.busy:
            return
        excluded = [f"{m}: {self.tree.set(m, 'note')}" for m in manuscripts if self.tree.set(m, "status") == "제외"]
        if excluded:
            messagebox.showwarning("등록할 수 없음", "\n".join(excluded))
            return
        if len(manuscripts) == 1:
            confirm_text = f"{manuscripts[0]}\n\n블로그에 공개합니다. 진행할까요?"
        else:
            listed = "\n".join(f"- {m}" for m in manuscripts)
            confirm_text = f"{len(manuscripts)}개 원고를 한 번에 블로그에 공개합니다.\n\n{listed}\n\n진행할까요?"
        if not messagebox.askyesno("등록", confirm_text):
            return
        registered = [m for m in manuscripts if self.tree.set(m, "status") == "등록됨"]
        if registered and not messagebox.askyesno(
            "갱신",
            f"이미 등록된 글 {len(registered)}개를 원고 내용으로 덮어씁니다:\n"
            + "\n".join(f"- {m}" for m in registered)
            + "\n\n계속할까요?",
        ):
            return
        for name in STEPS:
            self.mark(name, "")
        open_browser = self.open_browser_var.get()
        # Already confirmed above, so the pipeline's own update question is answered yes.
        self.start(
            lambda: publish_many(
                self.root_dir,
                manuscripts,
                self.events.put,
                confirm_update=lambda _posts: True,
                open_browser=open_browser,
            )
        )

    def start(self, job) -> None:
        self.busy = True
        self.preview_button.state(["disabled"])
        self.publish_button.state(["disabled"])

        def work() -> None:
            try:
                self.events.put(job())
            except Exception as error:  # Shown in the window and the log; the pipeline logs its own steps.
                self.events.put(error)

        threading.Thread(target=work, daemon=True).start()

    def drain(self) -> None:
        while not self.events.empty():
            item = self.events.get()
            if isinstance(item, Event):
                if item.kind == "step":
                    self.mark(item.step, item.state)
                else:
                    self.write(item.text)
            else:
                self.finish(item)
        self.window.after(100, self.drain)

    def finish(self, result: Outcome | Exception | list[str]) -> None:
        self.busy = False
        self.preview_button.state(["!disabled"])
        self.publish_button.state(["!disabled"])
        if self.dev_server.started_by_tool:
            self.server_label.configure(text="미리보기 서버: 실행 중")
        if isinstance(result, Outcome):
            self.last_log = result.log
            if result.ok:
                if len(result.urls) > 1:
                    listed = "\n".join(result.urls)
                    messagebox.showinfo("완료", f"{len(result.urls)}개 글 공개됨:\n{listed}\n\n목록: {result.url}")
                else:
                    messagebox.showinfo("완료", f"공개됨: {result.url}")
            else:
                step = STEP_LABEL.get(result.failed_step, result.failed_step)
                messagebox.showerror("실패", f"실패 단계: {step}\n{result.message}\n\n로그: {result.log}")
            self.refresh()
        elif isinstance(result, list):
            self.write(f"미리보기를 브라우저로 열었습니다 ({len(result)}건): {', '.join(result)}")
        elif isinstance(result, Exception):
            message = result.message if isinstance(result, StepError) else str(result)
            self.write(f"오류: {message}")
            messagebox.showerror("오류", message)

    def mark(self, step: str, state: str) -> None:
        if step in self.step_labels:
            self.step_labels[step].configure(text=f"{STATE_MARK.get(state, '·')} {STEP_LABEL[step]}")

    def write(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def open_log(self) -> None:
        """Opens the last run's log, or the log folder when nothing has run yet in this window."""
        target = self.last_log or self.root_dir / "logs" / "publish"
        if not target.exists():
            messagebox.showinfo("로그", "아직 로그가 없습니다.")
        elif os.name == "nt":
            os.startfile(target)
        else:
            messagebox.showinfo("로그", str(target))


def run_window(root_dir: Path) -> None:
    PublishWindow(root_dir).window.mainloop()
