import os
import time
import threading
import tkinter as tk
from tkinter import scrolledtext
import queue
import logging
from datetime import datetime
from pathlib import Path

SERIAL_PORT = '/tmp/tcs0'
LOG_FILE = 'tcs-slif.log'
JCMT_LOG_ROOT = Path('/jac_logs/')

now = datetime.utcnow()
timestamp = f'{now.year}{now.month:02}{now.day:02}'
if (JCMT_LOG_ROOT / timestamp).is_dir():
    LOG_FILE = JCMT_LOG_ROOT / timestamp / 'tcs-slif.log'

# Setup logging
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)

# command list for autocompletion
COMMANDS = [
    'END_OBS_AFTER_SEQ',
    'GET_AIRMASS',
    'GET_GUIDING',
    'GET_IMAGE_SCALE',
    'GET_OBSERVATORY',
    'GET_OFFSETS',
    'GET_SMU',
    'GET_STATE',
    'GET_SYSTEM',
    'GET_TARGET',
    'GET_TEL_BASE',
    'GET_TIME',
    'GET_ONSOURCE',
    'GET_TSPOSN',
    'NOD',
    'OBSERVE',
    'AOFFSET',
    'OFFSET',
    'TOFFSET',
    'XOFFSET',
    'SET_BASE_HERE',
    'SET_GUIDING',
    'SET_POFFSET',
    'SET_TARGET',
    'SLEW',
    'SET_TEL_OFFSET',
    'MOVE_TEL_OFFSET'
]


class SLIF_GUI:
    def __init__(self, root):
        self.root = root
        self.root.title(f'TCS SLIF Console - {SERIAL_PORT}')

        # Configure grid
        self.root.rowconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=0)
        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=0)

        # Output display
        self.output_box = scrolledtext.ScrolledText(self.root, wrap=tk.WORD)
        self.output_box.grid(row=0, column=0, columnspan=2, sticky='nsew', padx=10, pady=10)
        self.output_box.config(state=tk.DISABLED)

        # Tags for colors
        self.output_box.tag_configure('recv', foreground='black')
        self.output_box.tag_configure('send', foreground='blue')
        self.output_box.tag_configure('status', foreground='gray', font=('TkDefaultFont', 9, 'italic'))

        # Input
        self.input_entry = tk.Entry(self.root)
        self.input_entry.grid(row=1, column=0, sticky='ew', padx=(10, 5), pady=(0, 10))
        self.input_entry.bind('<Return>', self.send_input)
        self.input_entry.bind('<Tab>', self.autocomplete)

        # Send button
        self.send_button = tk.Button(self.root, text='Send', command=self.send_input)
        self.send_button.grid(row=1, column=1, sticky='ew', padx=(0, 10), pady=(0, 10))

        # Thread comms
        self.incoming_queue = queue.Queue()
        self.device_fd = None

        self.read_thread = threading.Thread(target=self.reader_loop, daemon=True)
        self.read_thread.start()

        self.root.after(100, self.check_incoming)

    def append_output(self, text, tag='recv'):
        self.output_box.config(state=tk.NORMAL)
        self.output_box.insert(tk.END, text, tag)
        self.output_box.see(tk.END)
        self.output_box.config(state=tk.DISABLED)

        if tag == 'send':
            logging.info(f'[SEND] {text.strip()}')
        elif tag == 'recv':
            logging.info(f'[RECV] {text.strip()}')
        elif tag == 'status':
            logging.info(f'[STATUS] {text.strip()}')

    def send_input(self, event=None):
        text = self.input_entry.get()
        if text:
            self.append_output(f'> {text}\n', 'send')
            if self.device_fd is not None:
                try:
                    os.write(self.device_fd, text.encode() + b'\n')
                except OSError as e:
                    self.append_output(f'[ERROR writing to device: {e}]\n', 'status')
        self.input_entry.delete(0, tk.END)

    def autocomplete(self, event):
        '''Auto-complete command on Tab key.'''
        current = self.input_entry.get()
        matches = [cmd for cmd in COMMANDS if cmd.startswith(current)]
        if len(matches) == 1:
            self.input_entry.delete(0, tk.END)
            self.input_entry.insert(0, matches[0])
            return 'break'  # Prevent default Tab behavior
        elif len(matches) > 1:
            # Show matches in output box
            self.append_output(f'[Matches: {", ".join(matches)}]\n', 'status')
            return 'break'
        return None  # No match, let Tab behave normally

    def reader_loop(self):
        while True:
            if self.device_fd is None:
                try:
                    if os.path.exists(SERIAL_PORT):
                        self.device_fd = os.open(SERIAL_PORT, os.O_RDWR | os.O_NONBLOCK)
                        self.incoming_queue.put(('status', '[Connected]\n'))
                    else:
                        time.sleep(1)
                        continue
                except OSError:
                    time.sleep(1)
                    continue

            try:
                data = os.read(self.device_fd, 4096)
                if data:
                    self.incoming_queue.put(('recv', data.decode(errors='replace')))
                else:
                    os.close(self.device_fd)
                    self.device_fd = None
                    self.incoming_queue.put(('status', '[Disconnected]\n'))
            except BlockingIOError:
                time.sleep(0.05)
            except OSError:
                try:
                    os.close(self.device_fd)
                except Exception:
                    pass
                self.device_fd = None
                self.incoming_queue.put(('status', '[Disconnected]\n'))
                time.sleep(1)

    def check_incoming(self):
        while not self.incoming_queue.empty():
            tag, text = self.incoming_queue.get_nowait()
            self.append_output(text, tag)
        self.root.after(100, self.check_incoming)


if __name__ == '__main__':
    root = tk.Tk()
    app = SLIF_GUI(root)
    root.mainloop()
