"""Dialog ręcznego sprawdzania i instalacji aktualizacji."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout

from inyfinn_resizer import __version__
from inyfinn_resizer.app.dialogs.base_dialog import DIALOG_STACK_GAP, AppDialog, apply_dialog_layout
from inyfinn_resizer.utils.update_errors import friendly_update_error


class UpdateDialog(AppDialog):
    install_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Aktualizacje")
        self.setMinimumWidth(420)
        self.setModal(False)

        root = QVBoxLayout(self)
        apply_dialog_layout(root, spacing=DIALOG_STACK_GAP)

        self._status = QLabel("Sprawdzanie nowej wersji…")
        self._status.setWordWrap(True)
        self._status.setObjectName("updateDialogStatus")
        root.addWidget(self._status)

        # Techniczny tekst błędu tylko na żądanie.
        self._details_btn = QPushButton("Pokaż szczegóły")
        self.polish_button(self._details_btn, link=True)
        self._details_btn.clicked.connect(self._toggle_details)
        self._details_btn.hide()
        root.addWidget(self._details_btn, 0, Qt.AlignLeft)
        self._details = QLabel()
        self._details.setObjectName("updateDialogHint")
        self._details.setWordWrap(True)
        self._details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._details.hide()
        root.addWidget(self._details)

        self._hint = QLabel(
            "Pakiet pobiera się w tle — możesz normalnie korzystać z aplikacji. "
            "Instalacja nastąpi dopiero po kliknięciu „Zainstaluj” (aplikacja "
            "zostanie wtedy zamknięta i uruchomiona ponownie)."
        )
        self._hint.setWordWrap(True)
        self._hint.setObjectName("updateDialogHint")
        self._hint.hide()
        root.addWidget(self._hint)

        self._progress = QProgressBar()
        self._progress.setObjectName("updateDialogProgress")
        self._progress.setRange(0, 100)
        self._progress.hide()
        root.addWidget(self._progress)

        self._action_btn = QPushButton("Pobierz i zainstaluj")
        self.polish_button(self._action_btn, primary=True)
        self._action_btn.setObjectName("updateDialogAction")
        self._action_btn.hide()
        self._action_btn.clicked.connect(self.install_requested.emit)
        root.addWidget(self._action_btn, 0, Qt.AlignRight)

        # Zawsze widoczne: gdy auto-aktualizacja zawiedzie, nowa wersja jest o jedno kliknięcie.
        buttons = QHBoxLayout()
        self._manual_btn = QPushButton("Pobierz ręcznie")
        self.polish_button(self._manual_btn, link=True)
        self._manual_btn.setObjectName("updateDialogManual")
        self._manual_btn.setToolTip("Otwiera stronę z najnowszą wersją (plik setup.exe)")
        self._manual_btn.clicked.connect(self._open_releases)
        buttons.addWidget(self._manual_btn)
        buttons.addStretch(1)
        self._close_btn = QPushButton("Zamknij")
        self.polish_button(self._close_btn, link=True)
        self._close_btn.clicked.connect(self.close)
        buttons.addWidget(self._close_btn)
        root.addLayout(buttons)

        self._ready_version: str | None = None

    def _set_details(self, message: str) -> None:
        self._details.setText(message)
        self._details.hide()
        self._details_btn.setText("Pokaż szczegóły")
        self._details_btn.setVisible(bool(message))

    def _toggle_details(self) -> None:
        show = not self._details.isVisible()
        self._details.setVisible(show)
        self._details_btn.setText("Ukryj szczegóły" if show else "Pokaż szczegóły")
        self.adjustSize()

    def _open_releases(self) -> None:
        from inyfinn_resizer.app.update_manager import UpdateManager

        UpdateManager.open_releases_page()

    def set_checking(self) -> None:
        self._status.setText("Sprawdzanie nowej wersji na GitHub…")
        self._set_details("")
        self._hint.hide()
        self._progress.hide()
        self._action_btn.hide()
        self._action_btn.setEnabled(False)

    def set_up_to_date(self) -> None:
        self._status.setText(f"Masz najnowszą wersję ({__version__}).")
        self._hint.hide()
        self._progress.hide()
        self._action_btn.hide()

    def set_check_failed(self, message: str) -> None:
        self._status.setText(
            f"Nie udało się sprawdzić aktualizacji. {friendly_update_error(message)}\n\n"
            "Najnowszą wersję pobierzesz też przyciskiem „Pobierz ręcznie”."
        )
        self._set_details(message)
        self._hint.hide()
        self._progress.hide()
        self._action_btn.hide()

    def set_update_available(self, version: str, *, cached: bool) -> None:
        self._ready_version = version
        self._set_details("")
        self._status.setText(
            f"Dostępna nowa wersja: {version}\n"
            f"Obecna wersja: {__version__}"
        )
        self._hint.show()
        self._progress.hide()
        self._action_btn.show()
        self._action_btn.setEnabled(True)
        if cached:
            self._action_btn.setText("Zainstaluj i uruchom ponownie")
        else:
            self._action_btn.setText("Pobierz i zainstaluj")

    def set_downloading(self, received: int, total: int) -> None:
        self._action_btn.setEnabled(False)
        self._progress.show()
        version_label = f"v{self._ready_version}" if self._ready_version else "nowej wersji"
        if total > 0:
            pct = min(100, int(received * 100 / total))
            self._progress.setValue(pct)
            mb_r = received / (1024 * 1024)
            mb_t = total / (1024 * 1024)
            self._status.setText(
                f"Aktualizacja do {version_label}… {pct}% ({mb_r:.0f}/{mb_t:.0f} MB)"
            )
        else:
            self._progress.setRange(0, 0)
            mb_r = received / (1024 * 1024)
            self._status.setText(f"Aktualizacja do {version_label}… {mb_r:.0f} MB")

    def set_ready_to_install(self, version: str) -> None:
        self._ready_version = version
        self._progress.hide()
        self._progress.setRange(0, 100)
        self._status.setText(f"Pakiet v{version} jest gotowy do instalacji.")
        self._action_btn.setText("Zainstaluj i uruchom ponownie")
        self._action_btn.setEnabled(True)
        self._action_btn.show()

    def set_download_failed(self, message: str) -> None:
        self._progress.hide()
        self._status.setText(
            f"Pobieranie nie powiodło się. {friendly_update_error(message)}\n\n"
            "Spróbuj jeszcze raz albo kliknij „Pobierz ręcznie”."
        )
        self._set_details(message)
        if self._ready_version:
            self._action_btn.setText("Pobierz i zainstaluj")
            self._action_btn.setEnabled(True)
            self._action_btn.show()

    @property
    def target_version(self) -> str | None:
        return self._ready_version


class ManualDownloadDialog(AppDialog):
    """Aktualizacja się nie udała: zdanie po ludzku, techniczne logi pod „Pokaż szczegóły”, ręczne pobranie."""

    def __init__(self, text: str, details: str, parent=None, accept_text: str = "Pobierz ręcznie") -> None:
        super().__init__(parent)
        self.setWindowTitle("Aktualizacja")
        self.setMinimumWidth(460)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        root = QVBoxLayout(self)
        apply_dialog_layout(root, spacing=DIALOG_STACK_GAP)

        status = QLabel(text)
        status.setWordWrap(True)
        status.setObjectName("updateDialogStatus")
        root.addWidget(status)

        self._details_btn = QPushButton("Pokaż szczegóły")
        self.polish_button(self._details_btn, link=True)
        self._details_btn.clicked.connect(self._toggle_details)
        self._details_btn.setVisible(bool(details))
        root.addWidget(self._details_btn, 0, Qt.AlignLeft)
        self._details = QLabel(details)
        self._details.setObjectName("updateDialogHint")
        self._details.setWordWrap(True)
        self._details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._details.hide()
        root.addWidget(self._details)

        buttons = QHBoxLayout()
        close = QPushButton("Zamknij")
        self.polish_button(close, link=True)
        close.clicked.connect(self.reject)
        buttons.addWidget(close)
        buttons.addStretch(1)
        download = QPushButton(accept_text)
        self.polish_button(download, primary=True)
        download.setDefault(True)
        download.clicked.connect(self.accept)
        buttons.addWidget(download)
        root.addLayout(buttons)

    def _toggle_details(self) -> None:
        show = not self._details.isVisible()
        self._details.setVisible(show)
        self._details_btn.setText("Ukryj szczegóły" if show else "Pokaż szczegóły")
        self.adjustSize()
