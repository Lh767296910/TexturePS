import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import sys
import os

# 导入我们已经写好的处理逻辑
from make_seamless import process_dds

class RedirectText(object):
    def __init__(self, text_ctrl):
        self.output = text_ctrl

    def write(self, string):
        self.output.insert(tk.END, string)
        self.output.see(tk.END)

    def flush(self):
        pass

class SeamlessToolUI:
    def __init__(self, root):
        self.root = root
        self.root.title("DDS 无缝贴图处理工具 (Float16专版)")
        self.root.geometry("650x600")
        self.root.minsize(550, 500)
        
        self.file_paths = []
        self.output_dir_var = tk.StringVar(value="与原文件相同")
        
        self.create_widgets()
        
        # 重定向 stdout 到文本框
        sys.stdout = RedirectText(self.log_text)
        sys.stderr = RedirectText(self.log_text)

    def create_widgets(self):
        # 顶部：文件选择区域
        frame_top = ttk.LabelFrame(self.root, text="文件列表", padding=10)
        frame_top.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.listbox = tk.Listbox(frame_top, selectmode=tk.EXTENDED)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(frame_top, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)
        
        # 按钮区域
        frame_btns = ttk.Frame(self.root, padding=10)
        frame_btns.pack(fill=tk.X, padx=10)
        
        btn_add = ttk.Button(frame_btns, text="添加文件", command=self.add_files)
        btn_add.pack(side=tk.LEFT, padx=5)
        
        btn_clear = ttk.Button(frame_btns, text="清空列表", command=self.clear_files)
        btn_clear.pack(side=tk.LEFT, padx=5)
        
        # 输出设置区域
        frame_out = ttk.LabelFrame(self.root, text="输出设置", padding=10)
        frame_out.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(frame_out, text="保存位置:").pack(side=tk.LEFT, padx=5)
        entry_out = ttk.Entry(frame_out, textvariable=self.output_dir_var, state="readonly", width=40)
        entry_out.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        btn_out = ttk.Button(frame_out, text="选择目录", command=self.select_output_dir)
        btn_out.pack(side=tk.LEFT, padx=5)
        
        btn_out_reset = ttk.Button(frame_out, text="默认(同目录)", command=lambda: self.output_dir_var.set("与原文件相同"))
        btn_out_reset.pack(side=tk.LEFT, padx=5)

        # 参数设置区域
        frame_settings = ttk.LabelFrame(self.root, text="参数设置", padding=10)
        frame_settings.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(frame_settings, text="边缘过渡范围 (%) :").pack(side=tk.LEFT, padx=5)
        
        self.margin_var = tk.DoubleVar(value=10.0)
        self.margin_spinbox = ttk.Spinbox(frame_settings, from_=1.0, to=50.0, increment=1.0, textvariable=self.margin_var, width=5)
        self.margin_spinbox.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(frame_settings, text="(建议 5% - 20%)").pack(side=tk.LEFT, padx=5)
        
        # 底部：日志输出区域
        frame_bottom = ttk.LabelFrame(self.root, text="处理日志", padding=10)
        frame_bottom.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.log_text = tk.Text(frame_bottom, height=8, state=tk.NORMAL)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        log_scrollbar = ttk.Scrollbar(frame_bottom, orient=tk.VERTICAL, command=self.log_text.yview)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=log_scrollbar.set)
        
        # 开始处理按钮
        self.btn_start = ttk.Button(self.root, text="开始处理", command=self.start_processing)
        self.btn_start.pack(pady=10)

    def add_files(self):
        files = filedialog.askopenfilenames(
            title="选择 DDS 文件",
            filetypes=[("DDS 贴图文件", "*.dds"), ("所有文件", "*.*")]
        )
        for f in files:
            if f not in self.file_paths:
                self.file_paths.append(f)
                self.listbox.insert(tk.END, os.path.basename(f))

    def clear_files(self):
        self.file_paths.clear()
        self.listbox.delete(0, tk.END)
        self.log_text.delete(1.0, tk.END)

    def select_output_dir(self):
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.output_dir_var.set(dir_path)

    def start_processing(self):
        if not self.file_paths:
            messagebox.showwarning("提示", "请先添加需要处理的 DDS 文件！")
            return
            
        try:
            margin_percent = float(self.margin_var.get())
            if margin_percent <= 0 or margin_percent > 50:
                raise ValueError
        except ValueError:
            messagebox.showerror("错误", "边缘过渡范围必须在 1 到 50 之间！")
            return
            
        margin_ratio = margin_percent / 100.0
        
        out_dir = self.output_dir_var.get()
        out_dir_param = None if out_dir == "与原文件相同" else out_dir
        
        self.btn_start.config(state=tk.DISABLED)
        self.log_text.delete(1.0, tk.END)
        print(f"--- 开始处理 (边缘过渡范围: {margin_percent}%) ---")
        if out_dir_param:
            print(f"输出目录: {out_dir_param}")
        else:
            print("输出目录: 与原文件相同")
        
        # 使用多线程防止 UI 卡死
        threading.Thread(target=self.process_thread, args=(margin_ratio, out_dir_param), daemon=True).start()

    def process_thread(self, margin_ratio, out_dir_param):
        for path in self.file_paths:
            try:
                process_dds(path, margin_ratio=margin_ratio, output_dir=out_dir_param)
            except Exception as e:
                print(f"处理 {os.path.basename(path)} 时发生异常: {e}")
        
        print("--- 所有文件处理完成！ ---")
        # 恢复按钮状态
        self.root.after(0, lambda: self.btn_start.config(state=tk.NORMAL))

if __name__ == "__main__":
    root = tk.Tk()
    app = SeamlessToolUI(root)
    root.mainloop()
