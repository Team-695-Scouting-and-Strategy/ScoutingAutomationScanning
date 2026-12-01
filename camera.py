import queue
import threading
import time
import tkinter as tk

import cv2
from cv2_enumerate_cameras import enumerate_cameras
import customtkinter as ctk
from PIL import Image, ImageTk
import zxingcpp

class Camera:
    SCAN_CONFIRM_SECONDS = 0.5
    CAPTURE_WIDTH = 1280
    CAPTURE_HEIGHT = 720
    PREVIEW_INTERVAL_MS = 33

    def __init__(self, parent, on_scan=None):
        self.parent = parent
        self.on_scan = on_scan
        self.window = None
        self.preview_label = None
        self.status = None
        self.camera_menu = None
        self.capture = None
        self.after_id = None
        self.preview_image = None
        self.camera_options = {}
        self.pending_qr_bytes = None
        self.qr_detected_at = None
        self.scan_status = None
        self.preview_frame_count = 0
        self.refresh_in_progress = False
        self.camera_discovery_queue = queue.Queue()
        self.discovery_poll_id = None

        # Initialize capture worker synchronization fields.
        self.frame_lock = threading.Lock()
        self.latest_frame = None
        self.stop_event = threading.Event()
        self.qr_result = (None, None)
        self.grab_thread = None
        self.qr_thread = None

    @staticmethod
    def list_cameras():
        """Return unique CameraInfo objects from cv2_enumerate_cameras."""
        try:
            cameras = enumerate_cameras()
        except Exception:
            return []

        unique = []
        seen_paths = set()
        seen_indexes = set()

        for camera in cameras:
            path = getattr(camera, "path", None)
            if path:
                try:
                    real_index = int(str(path).rsplit("video", 1)[1])
                except (IndexError, ValueError):
                    real_index = None
                if real_index is not None:
                    if path in seen_paths or real_index in seen_indexes:
                        continue
                    seen_paths.add(path)
                    seen_indexes.add(real_index)

                    camera.index = real_index
                    camera.backend = getattr(cv2, "CAP_V4L2", cv2.CAP_ANY)
            unique.append(camera)

        if unique:
            return unique

        fallback = []
        for camera in cameras:
            if camera.index not in seen_indexes:
                seen_indexes.add(camera.index)
                fallback.append(camera)
        return fallback

    def show_video(self):
        if self.window is not None and self.window.winfo_exists():
            self.window.focus()
            return

        self.window = ctk.CTkToplevel(self.parent)
        self.window.title("Camera Preview")
        self.window.geometry("760x560")
        self.window.minsize(520, 400)
        self.window.grid_columnconfigure(0, weight=1)
        self.window.grid_rowconfigure(1, weight=1)
        self.window.protocol("WM_DELETE_WINDOW", self.close)

        controls = ctk.CTkFrame(self.window, fg_color="transparent")
        controls.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        controls.grid_columnconfigure(0, weight=1)

        self.camera_menu = ctk.CTkOptionMenu(
            controls,
            values=["Searching for cameras..."],
            command=self._select_camera,
        )
        self.camera_menu.grid(row=0, column=0, sticky="w", padx=(0, 8))
        ctk.CTkButton(
            controls,
            text="Refresh cameras",
            command=self.refresh_cameras,
        ).grid(row=0, column=1, sticky="e")

        preview = ctk.CTkFrame(
            self.window,
            fg_color=("gray90", "gray16"),
            corner_radius=8,
        )
        preview.grid(row=1, column=0, sticky="nsew", padx=16, pady=8)
        self.preview_label = tk.Label(
            preview,
            text="Searching for cameras...",
            background="#242424",
            foreground="white",
        )
        self.preview_label.pack(fill="both", expand=True, padx=4, pady=4)

        footer = ctk.CTkFrame(self.window, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=16, pady=(8, 16))
        footer.grid_columnconfigure(0, weight=1)
        self.status = ctk.CTkLabel(footer, text="")
        self.status.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            footer,
            text="Exit",
            fg_color="transparent",
            border_width=1,
            command=self.close,
        ).grid(row=0, column=1)

        self.refresh_cameras()

    def refresh_cameras(self):
        if self.refresh_in_progress:
            return

        self._release_camera()
        self.refresh_in_progress = True
        self.camera_menu.configure(values=["Searching for cameras..."], state="disabled")
        self.preview_label.configure(image="", text="Searching for cameras...")
        self.status.configure(text="Searching for cameras...")

        def discover():
            camera_ids = self.list_cameras()
            self.camera_discovery_queue.put(camera_ids)

        threading.Thread(target=discover, daemon=True).start()
        self.discovery_poll_id = self.window.after(100, self._poll_camera_discovery)

    def _poll_camera_discovery(self):
        if self.window is None or not self.window.winfo_exists():
            return

        try:
            camera_ids = self.camera_discovery_queue.get_nowait()
        except queue.Empty:
            self.window.after(100, self._poll_camera_discovery)
            return

        self._finish_camera_refresh(camera_ids)

    def _finish_camera_refresh(self, camera_ids):
        self.refresh_in_progress = False
        if self.window is None or not self.window.winfo_exists():
            return

        self.camera_options = {}
        for camera_info in camera_ids:
            name = getattr(camera_info, "name", None) or f"Camera {camera_info.index}"
            label = f"{name} ({camera_info.index})"
            self.camera_options[label] = camera_info

        if not camera_ids:
            self.camera_menu.configure(values=["No cameras found"], state="disabled")
            self.preview_label.configure(image="", text="No cameras found")
            self.status.configure(text="Connect a camera and refresh the list.")
            return

        labels = list(self.camera_options)
        self.camera_menu.configure(values=labels, state="normal")
        selected_label = labels[0]
        self.camera_menu.set(selected_label)
        self._open_camera(self.camera_options[selected_label])

    def _select_camera(self, label):
        camera_id = self.camera_options.get(label)
        if camera_id is not None:
            self._open_camera(camera_id)

    def _open_camera(self, camera_info):
        self._release_camera()
        camera_id = camera_info.index
        backend = getattr(camera_info, "backend", cv2.CAP_ANY)
        self.capture = cv2.VideoCapture(camera_id, backend)
        if not self.capture.isOpened():
            self._release_camera()
            self.status.configure(text=f"Could not open Camera {camera_id}.")
            self.preview_label.configure(image="", text="Camera unavailable")
            return

        self.capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.CAPTURE_WIDTH)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.CAPTURE_HEIGHT)
        try:
            self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass

        self.status.configure(
            text=(
                f"Showing Camera {camera_id} "
                f"({int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
                f"{int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT))})"
            )
        )
        self.pending_qr_bytes = None
        self.qr_detected_at = None
        self.scan_status = None
        self.preview_frame_count = 0
        self.last_barcode = None
        self.last_qr_bytes = None
        self.stop_event = threading.Event()
        self.latest_frame = None
        self.qr_result = (None, None)
        self._start_workers()
        self.after_id = self.window.after(33, self._update_preview)

    def _update_preview(self):
        self.after_id = None
        if self.window is None or not self.window.winfo_exists() or self.capture is None:
            return

        with self.frame_lock:
            frame = None if self.latest_frame is None else self.latest_frame.copy()

        if frame is None:
            self.after_id = self.window.after(33, self._update_preview)
            return

        barcode, qr_bytes = self.qr_result

        if barcode:
            position = barcode.position
            corners = [
                position.top_left,
                position.top_right,
                position.bottom_right,
                position.bottom_left,
            ]
            for start, end in zip(corners, corners[1:] + corners[:1]):
                cv2.line(frame, (start.x, start.y), (end.x, end.y), (60, 220, 80), 3)

        if qr_bytes:
            if qr_bytes != self.pending_qr_bytes:
                self.pending_qr_bytes = qr_bytes
                self.qr_detected_at = time.monotonic()
            elif time.monotonic() - self.qr_detected_at >= self.SCAN_CONFIRM_SECONDS:
                self.status.configure(text="QR code scanned.")
                self.close()
                if self.on_scan is not None:
                    self.on_scan(qr_bytes)
                return
            self._set_scan_status("QR code detected. Hold it steady...")
        else:
            self.pending_qr_bytes = None
            self.qr_detected_at = None
            self._set_scan_status("Center a QR code in the camera view.")

        preview_width = self.preview_label.winfo_width()
        preview_height = self.preview_label.winfo_height()
        if preview_width > 1 and preview_height > 1:
            preview_frame = cv2.resize(
                frame,
                (preview_width, preview_height),
                interpolation=cv2.INTER_AREA,
            )
        else:
            preview_frame = frame

        rgb_frame = cv2.cvtColor(preview_frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)
        try:
            self.preview_image = ImageTk.PhotoImage(pil_image)
            self.preview_label.configure(image=self.preview_image, text="")
        except tk.TclError:
            self.preview_label.configure(image="", text="Unable to display camera preview")

        self.after_id = self.window.after(33, self._update_preview)

    def _set_scan_status(self, text):
        if text != self.scan_status:
            self.status.configure(text=text)
            self.scan_status = text

    def _release_camera(self):
        if self.after_id is not None and self.window is not None:
            try:
                self.window.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None

        if getattr(self, "stop_event", None) is not None:
            self.stop_event.set()
            for thread in (
                getattr(self, "grab_thread", None),
                getattr(self, "qr_thread", None),
            ):
                if thread is not None:
                    thread.join(timeout=1.0)

        self.grab_thread = None
        self.qr_thread = None

        if self.capture is not None:
            self.capture.release()
            self.capture = None

        self.latest_frame = None
        self.qr_result = (None, None)
        self.pending_qr_bytes = None
        self.qr_detected_at = None
        self.last_barcode = None
        self.last_qr_bytes = None
        self.preview_frame_count = 0

    def close(self):
        self._release_camera()
        if self.window is not None and self.window.winfo_exists():
            if self.discovery_poll_id is not None:
                try:
                    self.window.after_cancel(self.discovery_poll_id)
                except Exception:
                    pass
                self.discovery_poll_id = None
            self.window.destroy()
        self.window = None
        self.refresh_in_progress = False

    def _start_workers(self):
        capture = self.capture
        if capture is None:
            return

        def grab_loop():
            while not self.stop_event.is_set():
                success, frame = capture.read()
                if not success:
                    time.sleep(0.01)
                    continue
                with self.frame_lock:
                    self.latest_frame = frame

        def qr_loop():
            while not self.stop_event.is_set():
                with self.frame_lock:
                    frame = None if self.latest_frame is None else self.latest_frame.copy()
                if frame is None:
                    time.sleep(0.01)
                    continue

                barcodes = zxingcpp.read_barcodes(
                    frame,
                    formats=zxingcpp.BarcodeFormat.QRCode,
                )
                barcode = barcodes[0] if barcodes else None
                qr_bytes = bytes(barcode.bytes) if barcode else None
                self.qr_result = (barcode, qr_bytes)
                time.sleep(0.05)

        self.grab_thread = threading.Thread(target=grab_loop, daemon=True, name="CameraGrab")
        self.qr_thread = threading.Thread(target=qr_loop, daemon=True, name="CameraQR")
        self.grab_thread.start()
        self.qr_thread.start()




