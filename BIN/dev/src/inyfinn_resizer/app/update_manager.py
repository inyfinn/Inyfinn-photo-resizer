"""Orkiestracja auto-update: check, download, status bar, toast, dialog, instalacja."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QThread, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QWidget

from inyfinn_resizer import __version__
from inyfinn_resizer.app.dialogs.message_boxes import ask_yes_no, show_info
from inyfinn_resizer.app.dialogs.update_dialog import ManualDownloadDialog, UpdateDialog
from inyfinn_resizer.app.user_settings import (
    load_update_auto_check,
    save_last_update_check,
    should_check_for_updates,
)
from inyfinn_resizer.app.widgets.update_status_bar import UpdateStatusBar
from inyfinn_resizer.app.widgets.update_toast import UpdateToast
from inyfinn_resizer.utils.app_log import log_event
from inyfinn_resizer.utils.install_layout import install_root, launcher_executable
from inyfinn_resizer.utils.update_apply import write_apply_script
from inyfinn_resizer.utils.update_cache import (
    cleanup_orphans,
    find_cached,
    package_dir,
    updates_dir,
)
from inyfinn_resizer.utils.update_release import ReleaseInfo
from inyfinn_resizer.utils.update_config import RELEASES_PAGE_URL
from inyfinn_resizer.utils.update_errors import friendly_update_error
from inyfinn_resizer.utils.update_leftovers import retry_leftovers
from inyfinn_resizer.utils.update_success import consume_pending_update, mark_pending_success
from inyfinn_resizer.utils.version_compare import is_newer
from inyfinn_resizer.workers.update_worker import CheckThread, DownloadThread, UpdateWorker


def _last_install_log(lines: int = 15) -> str:
    """Koniec dziennika skryptu instalacji (do „Szczegółów”), pusty, gdy go nie ma."""
    try:
        text = (updates_dir() / "update-install.log").read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""
    return "\n".join(text.splitlines()[-lines:])


class UpdateManager(QObject):
    def __init__(self, window: QWidget, status_bar: UpdateStatusBar | None = None) -> None:
        super().__init__(window)
        self._window = window
        self._host = window.centralWidget() or window
        self._status = status_bar
        self._toast = UpdateToast(self._host)
        self._toast.install_requested.connect(self._on_install)
        self._toast.dismiss_requested.connect(self._toast.hide_toast)

        if self._status is not None:
            self._status.cancel_requested.connect(self._on_cancel_download)
            self._status.install_requested.connect(self._on_install)

        self._dialog: UpdateDialog | None = None
        self._manual_flow = False
        self._install_after_download = False

        self._pending_release: ReleaseInfo | None = None
        self._ready_zip: Path | None = None
        self._ready_version: str | None = None

        self._check_thread: CheckThread | None = None
        self._check_worker: UpdateWorker | None = None
        self._download_thread: DownloadThread | None = None
        self._download_worker: UpdateWorker | None = None
        # Wątki, które jeszcze nie zgłosiły zakończenia — trzymamy referencję (patrz _retire_thread).
        self._retired_threads: list[QThread] = []

        self._progress_timer = QTimer(self)
        self._progress_timer.setInterval(500)
        self._progress_timer.timeout.connect(self._poll_download_progress)

        self._startup_check_done = False
        self._last_progress_received = 0
        self._last_progress_total = 0
        cleanup_orphans()

    @staticmethod
    def is_supported() -> bool:
        return getattr(sys, "frozen", False) and install_root() is not None

    def _pin_status_bar(self) -> None:
        status_bar = getattr(self._window, "statusBar", None)
        if callable(status_bar):
            status_bar().clearMessage()

    def _release_status_bar(self) -> None:
        restore = getattr(self._window, "restore_default_status_message", None)
        if callable(restore):
            restore()

    def attach(self) -> None:
        if not self.is_supported():
            return
        QTimer.singleShot(800, self._show_post_update_notice)
        if not load_update_auto_check():
            return
        if self._startup_check_done:
            return
        self._startup_check_done = True
        # Natychmiast po starcie — użytkownik musi od razu widzieć postęp.
        QTimer.singleShot(400, lambda: self.check_now(force=True))

    def _show_post_update_notice(self) -> None:
        result = consume_pending_update(__version__)
        if not result:
            return
        version, ok = result
        if not ok:
            # Skrypt instalacji padł bez własnego komunikatu: druga siatka, ręczne pobranie.
            log_event("Aktualizacja", f"v{version} nie zainstalowała się (jest {__version__})")
            if is_newer(version, __version__):
                self._offer_manual_download(
                    f"Nie udało się zainstalować wersji {version}. Nadal masz wersję {__version__}.",
                    _last_install_log(),
                )
            return
        log_event("Aktualizacja", f"potwierdzono v{version} po restarcie")
        root = install_root()
        leftovers = retry_leftovers(updates_dir(), root) if root else []
        if leftovers:
            self._show_leftovers(version, leftovers)
            return
        show_info(
            self._window,
            "Aktualizacja",
            f"Udało się zaktualizować do wersji {version}.",
        )

    def _show_leftovers(self, version: str, leftovers: list[Path]) -> None:
        """Aktualizacja się udała, ale kilku plików starej wersji nie dało się usunąć."""
        log_event("Aktualizacja", f"zostało {len(leftovers)} plików starej wersji")
        nb = " "
        n = len(leftovers)
        word = "plik" if n == 1 else "pliki" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "plików"
        text = (
            f"Udało się zaktualizować do wersji {version}. Program działa normalnie.\n\n"
            f"Windows nie pozwolił usunąć {n}{nb}{word} starej wersji (zwykle trzyma je antywirus). "
            f"Nie przeszkadzają. Usunę je przy następnej{nb}aktualizacji.\n\n"
            f"Chcesz od razu? Kliknij „Otwórz folder” i usuń pliki z{nb}listy w{nb}szczegółach "
            f"(pełne ścieżki można tam skopiować). Innych plików w{nb}tym folderze nie{nb}ruszaj."
        )
        details = "\n".join(str(p) for p in leftovers)
        if ManualDownloadDialog(text, details, self._window, accept_text="Otwórz folder").exec():
            # explorer /select zaznacza pierwszy plik z listy w jego folderze.
            subprocess.Popen(["explorer", "/select,", str(leftovers[0])])

    @staticmethod
    def open_releases_page() -> None:
        log_event("Aktualizacja", "otwarto stronę ręcznego pobrania")
        QDesktopServices.openUrl(QUrl(RELEASES_PAGE_URL))

    def _offer_manual_download(self, headline: str, details: str = "") -> None:
        why = friendly_update_error(details) if details else ""
        text = headline + (f"\n{why}" if why else "") + (
            "\n\nNajprościej zainstalować nową wersję ręcznie: pobierz plik setup.exe "
            "i uruchom go. Zajmie to minutę."
        )
        if ManualDownloadDialog(text, details, self._window).exec():
            self.open_releases_page()

    def open_manual_dialog(self) -> None:
        if not self.is_supported():
            show_info(
                self._window,
                "Aktualizacje",
                "Automatyczne aktualizacje działają w wersji EXE (portable).\n"
                "Uruchom zbudowaną aplikację InyfinnPhotoResizer.exe.",
            )
            return

        self._manual_flow = True
        if self._dialog is None:
            self._dialog = UpdateDialog(self._window)
            self._dialog.install_requested.connect(self._on_manual_install_clicked)
            self._dialog.destroyed.connect(self._on_dialog_closed)
        self._dialog.set_checking()
        self._dialog.show()
        self._dialog.raise_()
        self._dialog.activateWindow()

        cached = self._find_any_ready_newer()
        if cached:
            self._ready_version, zip_str = cached
            self._ready_zip = Path(zip_str)
            self._dialog.set_update_available(self._ready_version, cached=True)
            self._show_ready(self._ready_version, self._ready_zip)
            return

        save_last_update_check(time.time())
        self._start_check_thread()

    def _on_dialog_closed(self) -> None:
        self._dialog = None
        self._manual_flow = False
        self._install_after_download = False

    def check_now(self, *, force: bool = False) -> None:
        if not self.is_supported():
            return
        if not force and not should_check_for_updates():
            cached = self._find_any_ready_newer()
            if cached:
                self._show_ready(cached[0], Path(cached[1]))
            return
        if self._check_thread and self._check_thread.isRunning():
            return
        save_last_update_check(time.time())
        self._start_check_thread()

    def _find_any_ready_newer(self) -> tuple[str, str] | None:
        from inyfinn_resizer.utils.update_cache import list_packages

        for pkg in sorted(list_packages(), key=lambda p: p.downloaded_at, reverse=True):
            if not is_newer(pkg.version, __version__):
                continue
            return pkg.version, str(pkg.path)
        return None

    def _start_check_thread(self) -> None:
        if self._status is not None:
            self._pin_status_bar()
            self._status.set_checking()
        self._check_worker = UpdateWorker()
        self._check_thread = CheckThread(self._check_worker)
        self._check_worker.checked.connect(self._on_release_checked)
        self._check_worker.failed.connect(self._on_check_failed)
        self._check_thread.finished.connect(self._cleanup_check_thread)
        self._check_thread.start()

    def _retire_thread(self, thread, worker) -> None:
        """Zwalnia wątek dopiero, gdy naprawdę się zakończył.

        Sygnał finished() leci, zanim Qt oznaczy wątek jako zakończony. Jeśli w tym
        momencie zniknie ostatnia referencja z Pythona, ~QThread widzi działający wątek,
        woła qFatal i EXE ginie bez śladu (fast-fail 7). Stąd wait() + lista referencji.
        """
        if thread is not None:
            self._retired_threads.append(thread)
            if thread.wait(10000):
                self._retired_threads.remove(thread)
                thread.deleteLater()
        if worker is not None:
            worker.deleteLater()

    def _cleanup_check_thread(self) -> None:
        thread, worker = self._check_thread, self._check_worker
        self._check_thread = None
        self._check_worker = None
        self._retire_thread(thread, worker)

    def _on_check_failed(self, message: str) -> None:
        log_event("Aktualizacja", f"sprawdzenie nieudane: {message}")
        if self._status is not None:
            self._status.hide_bar()
            self._release_status_bar()
        if self._dialog and self._manual_flow:
            self._dialog.set_check_failed(message)

    def _on_release_checked(self, release: ReleaseInfo) -> None:
        if not isinstance(release, ReleaseInfo):
            return

        if not is_newer(release.version, __version__):
            if self._status is not None:
                self._status.hide_bar()
                self._release_status_bar()
            if self._dialog and self._manual_flow:
                self._dialog.set_up_to_date()
            return

        self._pending_release = release
        cached = find_cached(release.version, release.size or None)
        if cached is not None:
            self._ready_version = release.version
            self._ready_zip = cached.path
            if self._dialog and self._manual_flow:
                self._dialog.set_update_available(release.version, cached=True)
            else:
                self._show_ready(release.version, cached.path)
            if self._install_after_download:
                self._install_after_download = False
                self._on_install()
            return

        if self._dialog and self._manual_flow:
            self._dialog.set_update_available(release.version, cached=False)
            if self._install_after_download:
                self._start_download(release)
            return

        if self._status is not None:
            self._pin_status_bar()
            self._status.set_downloading(release.version, 0, release.size or 0)
        self._start_download(release)

    def _on_manual_install_clicked(self) -> None:
        if self._ready_zip and self._ready_version:
            self._on_install()
            return
        if self._pending_release:
            self._install_after_download = True
            self._start_download(self._pending_release)
            return
        if self._check_thread and self._check_thread.isRunning():
            self._install_after_download = True
            return
        save_last_update_check(time.time())
        self._install_after_download = True
        self._start_check_thread()

    def _on_cancel_download(self) -> None:
        if self._download_worker is not None:
            self._download_worker.request_cancel()
        self._progress_timer.stop()
        self._install_after_download = False
        if self._status is not None:
            self._status.hide_bar()
            self._release_status_bar()
        self._toast.hide_toast()
        log_event("Aktualizacja", "pobieranie anulowane przez użytkownika")

    def _start_download(self, release: ReleaseInfo) -> None:
        if self._download_thread and self._download_thread.isRunning():
            return
        if self._status is not None:
            self._pin_status_bar()
            self._status.set_downloading(release.version, 0, release.size or 0)
        self._download_worker = UpdateWorker()
        self._download_worker.download_ready.connect(
            self._on_download_ready,
            Qt.ConnectionType.QueuedConnection,
        )
        self._download_worker.failed.connect(
            self._on_download_failed,
            Qt.ConnectionType.QueuedConnection,
        )
        self._download_thread = DownloadThread(self._download_worker, release)
        self._download_thread.finished.connect(self._cleanup_download_thread)
        self._last_progress_received = 0
        self._last_progress_total = release.size or 0
        self._progress_timer.start()
        self._download_thread.start()

    def _poll_download_progress(self) -> None:
        worker = self._download_worker
        if worker is None:
            return
        received = worker.progress_received
        total = worker.progress_total
        if received == self._last_progress_received and total == self._last_progress_total:
            return
        self._last_progress_received = received
        self._last_progress_total = total
        self._apply_download_progress_ui(received, total)

    def _apply_download_progress_ui(self, received: int, total: int) -> None:
        version = self._pending_release.version if self._pending_release else (self._ready_version or "")
        if self._status is not None and version:
            self._status.set_downloading(version, received, total)
        if self._dialog and self._manual_flow:
            self._dialog.set_downloading(received, total)

    def _cleanup_download_thread(self) -> None:
        self._progress_timer.stop()
        thread, worker = self._download_thread, self._download_worker
        self._download_thread = None
        self._download_worker = None
        self._retire_thread(thread, worker)

    def _on_download_ready(self, version: str, zip_path: str) -> None:
        if self._last_progress_received:
            self._apply_download_progress_ui(
                self._last_progress_received,
                self._last_progress_total,
            )
        self._ready_version = version
        self._ready_zip = Path(zip_path)
        log_event("Aktualizacja", f"pobrano v{version}")

        if self._dialog and self._manual_flow:
            self._dialog.set_ready_to_install(version)

        if self._install_after_download:
            self._install_after_download = False
            self._on_install()
            return

        self._show_ready(version, self._ready_zip)

    def _on_download_failed(self, message: str) -> None:
        log_event("Aktualizacja", f"pobieranie nieudane: {message}")
        self._progress_timer.stop()
        self._install_after_download = False
        self._toast.hide_toast()
        if self._status is not None:
            self._status.hide_bar()
            self._release_status_bar()
        if self._dialog and self._manual_flow:
            self._dialog.set_download_failed(message)

    def _show_ready(self, version: str, zip_path: Path) -> None:
        self._ready_version = version
        self._ready_zip = zip_path
        if self._status is not None:
            self._pin_status_bar()
            self._status.set_ready(version)
        self._toast.set_ready(version)
        self._toast.show_non_blocking()
        self._toast.reposition(self._host)

    def _on_install(self) -> None:
        if not self._ready_zip or not self._ready_version:
            return
        root = install_root()
        launcher = launcher_executable()
        if root is None or launcher is None or not self._ready_zip.is_file():
            return

        current = __version__
        target = self._ready_version
        if not ask_yes_no(
            self._window,
            "Instalacja aktualizacji",
            f"Czy zainstalować aktualizację z wersji {current} do wersji {target}?\n\n"
            f"Aplikacja zostanie zamknięta. Pojawi się okno postępu instalacji, "
            f"a po zakończeniu program uruchomi się ponownie.",
        ):
            return

        try:
            pkg_dir = package_dir(self._ready_version)
            script = write_apply_script(
                zip_path=self._ready_zip,
                install_root=root,
                version=self._ready_version,
                launcher=launcher,
                package_dir=pkg_dir,
            )
            self._launch_installer(script)
        except Exception as exc:  # noqa: BLE001 — instalator NIGDY nie może cicho paść
            log_event("Aktualizacja", f"BŁĄD uruchomienia instalatora: {exc!r}")
            self._offer_manual_download(
                f"Nie udało się zainstalować wersji {target}. Twoja wersja działa dalej.",
                repr(exc),
            )
            return

        mark_pending_success(self._ready_version)
        log_event("Aktualizacja", f"instalacja v{self._ready_version}")
        self._toast.hide_toast()
        if self._status is not None:
            self._status.hide_bar()
        QApplication.instance().quit()

    def _launch_installer(self, script: Path) -> None:
        """Uruchamia skrypt PowerShell instalatora w osobnym procesie.

        W wersji EXE (PyInstaller windowed) proces rodzica nie ma prawidłowych
        uchwytów stdin/stdout/stderr — bez jawnego DEVNULL Popen podnosi
        OSError [WinError 6] i instalacja cicho pada. Dlatego jawnie
        przekierowujemy wszystkie strumienie.
        """
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        subprocess.Popen(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-STA",
                "-File",
                str(script),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
            close_fds=True,
        )

    def reposition_toast(self) -> None:
        self._toast.reposition(self._host)
