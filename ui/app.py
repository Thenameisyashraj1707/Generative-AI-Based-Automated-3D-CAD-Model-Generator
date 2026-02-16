import tkinter as tk
from tkinter import ttk, messagebox

# ✅ FIXED IMPORT (absolute import)
from main import generate_from_prompt, list_supported


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("API 6A Bonnet Generator (Local)")
        self.geometry("820x520")
        self.resizable(False, False)

        self._build_ui()

    def _build_ui(self):
        # Header
        header = ttk.Label(
            self,
            text="API 6A Bonnet Generator (Prompt → Dataset → CAD → STEP)",
            font=("Segoe UI", 14, "bold"),
        )
        header.pack(pady=12)

        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        # Prompt section
        prompt_frame = ttk.LabelFrame(container, text="Prompt Input", padding=12)
        prompt_frame.pack(fill="x")

        ttk.Label(prompt_frame, text="Enter prompt:", font=("Segoe UI", 10)).pack(anchor="w")

        self.prompt_entry = ttk.Entry(prompt_frame, width=110)
        self.prompt_entry.pack(pady=8, fill="x")
        self.prompt_entry.insert(0, "Generate API 6A 2-1/16 10k PSI bonnet")

        btn_row = ttk.Frame(prompt_frame)
        btn_row.pack(fill="x", pady=6)

        self.generate_btn = ttk.Button(btn_row, text="Generate STEP", command=self.on_generate)
        self.generate_btn.pack(side="left")

        self.supported_btn = ttk.Button(btn_row, text="Show Supported Sizes", command=self.on_show_supported)
        self.supported_btn.pack(side="left", padx=10)

        self.clear_btn = ttk.Button(btn_row, text="Clear", command=lambda: self.prompt_entry.delete(0, tk.END))
        self.clear_btn.pack(side="left")

        # Status + output
        status_frame = ttk.LabelFrame(container, text="Status / Output", padding=12)
        status_frame.pack(fill="both", expand=True, pady=12)

        self.status_var = tk.StringVar(value="Ready.")
        self.status_label = ttk.Label(status_frame, textvariable=self.status_var, font=("Segoe UI", 10))
        self.status_label.pack(anchor="w")

        self.output_text = tk.Text(status_frame, height=14, wrap="word")
        self.output_text.pack(fill="both", expand=True, pady=10)

        # Footer
        footer = ttk.Label(
            self,
            text="Tip: If a size/class is not supported, add it once to data/api6a.csv (approved dataset).",
            font=("Segoe UI", 9),
        )
        footer.pack(pady=6)

    def log(self, msg: str):
        self.output_text.insert(tk.END, msg + "\n")
        self.output_text.see(tk.END)

    def set_status(self, msg: str):
        self.status_var.set(msg)
        self.update_idletasks()

    def on_generate(self):
        prompt = self.prompt_entry.get().strip()
        if not prompt:
            messagebox.showerror("Error", "Please enter a prompt.")
            return

        try:
            self.generate_btn.config(state="disabled")
            self.set_status("Generating STEP... please wait")
            self.log(f"> Prompt: {prompt}")

            out_path = generate_from_prompt(prompt)

            self.log(f"✅ STEP created: {out_path}")
            self.set_status("Done ✅")
            messagebox.showinfo("Success", f"STEP file created:\n{out_path}")

        except Exception as e:
            self.set_status("Error ❌")
            self.log(f"❌ Error: {e}")
            messagebox.showerror("Generation failed", str(e))

        finally:
            self.generate_btn.config(state="normal")

    def on_show_supported(self):
        try:
            df = list_supported()
            text = df.to_string(index=False)
            self.log("\n--- Supported (size, pressure) in your dataset ---")
            self.log(text)
            self.log("--- End ---\n")
            self.set_status("Supported list loaded ✅")
        except Exception as e:
            self.set_status("Error ❌")
            self.log(f"❌ Error reading dataset: {e}")
            messagebox.showerror("Dataset error", str(e))


if __name__ == "__main__":
    # Better DPI scaling on Windows
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    app = App()
    app.mainloop()
