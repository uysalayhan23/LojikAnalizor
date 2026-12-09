"""Inline display controls for the existing WaveWorkbench, not a new window."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font
from wave_display_profile import DisplayProfile, load_profile, save_profile


class WaveDisplayControls:
    def init_display_profile(self):
        self.display_names = ('',) * 8
        bar = self.section_row('edges', padding=3)
        ttk.Label(bar, text=self.t('Kanal etiketi', 'Channel label')).pack(side='left', padx=2)
        self.display_channel = ttk.Combobox(bar, state='readonly', values=tuple(f'CH{i}' for i in range(1,9)), width=5)
        self.display_channel.current(0)
        self.display_channel.pack(side='left', padx=2)
        self.display_name = tk.StringVar(self.window)
        entry = ttk.Entry(bar, textvariable=self.display_name, width=24)
        entry.pack(side='left', padx=2)
        self.display_channel.bind('<<ComboboxSelected>>', lambda e: self.refresh_display_editor())
        entry.bind('<Return>', lambda e: self.apply_display_name())
        self.display_apply = ttk.Button(bar, text=self.t('Uygula', 'Apply'), command=self.apply_display_name)
        self.display_apply.pack(side='left', padx=2)
        self.display_save = ttk.Button(bar, text=self.t('Görünümü kaydet', 'Save display'), command=self.choose_save_display)
        self.display_save.pack(side='left', padx=2)
        self.display_load = ttk.Button(bar, text=self.t('Görünümü yükle', 'Load display'), command=self.choose_load_display)
        self.display_load.pack(side='left', padx=2)

    def display_profile(self):
        return DisplayProfile(self.display_names, tuple(v.get() for v in self.channel_visibility))

    def channel_identity(self, bit):
        # R20 default path remains byte-for-byte identical for unnamed channels.
        name = getattr(self, 'display_names', ('',) * 8)[bit]
        return f'CH{bit+1}' + (f' ({name})' if name else '')

    def refresh_display_editor(self):
        self.display_name.set(self.display_names[self.display_channel.current()])

    def display_error(self, exc):
        # Do not interpolate untrusted JSON or filenames into the UI.
        if isinstance(exc, FileExistsError):
            detail = self.t('Dosya zaten var; üzerine yazılmadı.', 'File already exists; not overwritten.')
        elif isinstance(exc, ValueError):
            detail = self.t('Geçersiz etiket veya profil. En çok 24 karakter; Latin harfleri, rakamlar ve sınırlı noktalama.', 'Invalid label or profile. Up to 24 characters; Latin letters, digits and limited punctuation.')
        else:
            detail = self.t('Dosya işlemi başarısız; mevcut profil korunuyor.', 'File operation failed; existing profile is preserved.')
        messagebox.showerror(self.t('Görüntüleme profili', 'Display profile'), detail, parent=self.window)

    def apply_display_name(self):
        if self.closing: return
        try:
            profile = self.display_profile().renamed(self.display_channel.current(), self.display_name.get())
        except ValueError as exc:
            self.display_error(exc); return
        self.display_names = profile.names
        self.refresh_display_editor()
        self.draw()

    def apply_display_profile(self, profile):
        if self.closing: return
        if type(profile) is not DisplayProfile: raise ValueError('expected DisplayProfile')
        # Validation completed before any widget or presentation state changes.
        self.display_names = profile.names
        for var, visible in zip(self.channel_visibility, profile.visible):
            var.set(visible)
        self.refresh_display_editor()
        self.draw()

    def choose_save_display(self):
        if self.closing: return
        path = filedialog.asksaveasfilename(parent=self.window, title=self.t('Yeni görüntüleme profili', 'New display profile'), defaultextension='.json', filetypes=[(self.t('Görüntüleme JSON', 'Display JSON'), '*.json')])
        if not path or self.closing: return
        try: save_profile(path, self.display_profile())
        except (ValueError, OSError) as exc: self.display_error(exc)

    def choose_load_display(self):
        if self.closing: return
        path = filedialog.askopenfilename(parent=self.window, title=self.t('Görüntüleme profili yükle', 'Load display profile'), filetypes=[(self.t('Görüntüleme JSON', 'Display JSON'), '*.json')])
        if not path or self.closing: return
        try: profile = load_profile(path)
        except (ValueError, OSError) as exc:
            self.display_error(exc); return
        self.apply_display_profile(profile)

    def plot_geometry(self):
        # Unnamed R20 profiles preserve the exact 65 px plot origin.
        # Named rows get a bounded gutter. Always leave most width for samples.
        width = self.canvas.winfo_width()
        names = getattr(self, 'display_names', ('',) * 8)
        named = any(names[bit] for bit in self.visible_bits())
        left = min(230, max(65, width // 4)) if named else 65
        return left, max(1, width - left - 15)

    def plot_channel_label(self, bit, label_font, gutter):
        identity = self.channel_identity(bit)
        if not getattr(self, 'display_names', ('',) * 8)[bit]: return identity
        measure = font.Font(root=self.window, font=label_font).measure
        if measure(identity) <= gutter - 12: return identity
        # CH prefix is never elided; exact complete identity stays in status.
        prefix = f'CH{bit+1}'
        for size in range(len(self.display_names[bit])-1, 0, -1):
            label = f'{prefix} ({self.display_names[bit][:size]}…)'
            if measure(label) <= gutter - 12: return label
        return prefix
