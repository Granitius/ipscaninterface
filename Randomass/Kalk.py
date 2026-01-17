import sys
import subprocess

# проверяем customtkinter
try:
    import customtkinter as ctk
except ImportError:
    print("установка customtkinter...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "customtkinter"])
    import customtkinter as ctk

import threading
import socket
import subprocess
import os
from datetime import datetime

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class scanner:
    def __init__(self):
        self.app = ctk.CTk()
        self.app.geometry("700x500")
        self.app.title("сканер сети")
        
        self.setup_ui()
        self.scan_results = []
        
    def setup_ui(self):
        title = ctk.CTkLabel(self.app, text="сканер сети", font=("Arial", 20, "bold"))
        title.pack(pady=10)
        
        settings_frame = ctk.CTkFrame(self.app)
        settings_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(settings_frame, text="сеть:").grid(row=0, column=0, padx=5, pady=5)
        self.network_entry = ctk.CTkEntry(settings_frame, width=150)
        self.network_entry.insert(0, self.get_local_network())
        self.network_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ctk.CTkLabel(settings_frame, text="от:").grid(row=0, column=2, padx=5)
        self.from_entry = ctk.CTkEntry(settings_frame, width=50)
        self.from_entry.insert(0, "1")
        self.from_entry.grid(row=0, column=3, padx=5)
        
        ctk.CTkLabel(settings_frame, text="до:").grid(row=0, column=4, padx=5)
        self.to_entry = ctk.CTkEntry(settings_frame, width=50)
        self.to_entry.insert(0, "20")
        self.to_entry.grid(row=0, column=5, padx=5)
        
        button_frame = ctk.CTkFrame(self.app)
        button_frame.pack(pady=10)
        
        self.scan_button = ctk.CTkButton(button_frame, text="сканировать", command=self.start_scan_thread, width=120)
        self.scan_button.pack(side="left", padx=5)
        
        self.save_button = ctk.CTkButton(button_frame, text="сохранить", command=self.save_results, width=120, state="disabled")
        self.save_button.pack(side="left", padx=5)
        
        self.progress_label = ctk.CTkLabel(self.app, text="готов к сканированию")
        self.progress_label.pack(pady=5)
        
        self.progress_bar = ctk.CTkProgressBar(self.app, width=400)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=5)
        
        self.output_text = ctk.CTkTextbox(self.app, width=650, height=250)
        self.output_text.pack(pady=10, padx=20)
        
        self.status_label = ctk.CTkLabel(self.app, text="статус: готов", anchor="w")
        self.status_label.pack(fill="x", padx=20, pady=5)
        
    def get_local_network(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ".".join(ip.split(".")[:3])
        except:
            return "192.168.1"
    
    def start_scan_thread(self):
        thread = threading.Thread(target=self.scan_network)
        thread.daemon = True
        thread.start()
    
    def scan_network(self):
        network = self.network_entry.get().rstrip(".")
        start = int(self.from_entry.get())
        end = int(self.to_entry.get())
        
        self.scan_button.configure(state="disabled")
        self.save_button.configure(state="disabled")
        self.scan_results = []
        self.output_text.delete("1.0", "end")
        
        total = end - start + 1
        
        self.update_status(f"сканирование {network}.{start}-{end}")
        self.output_text.insert("end", f"начато сканирование сети {network}.{start}-{end}\n")
        self.output_text.insert("end", "-" * 50 + "\n")
        
        online_count = 0
        
        for i in range(start, end + 1):
            current = i - start + 1
            ip = f"{network}.{i}"
            
            self.progress_bar.set(current / total)
            self.progress_label.configure(text=f"сканирование {ip} ({current}/{total})")
            
            if self.ping_host(ip):
                open_ports = self.scan_ports(ip)
                self.scan_results.append({
                    "ip": ip,
                    "status": "online",
                    "ports": open_ports,
                    "time": datetime.now().strftime("%H:%M:%S")
                })
                online_count += 1
                self.output_text.insert("end", f"{ip}: онлайн, порты: {open_ports if open_ports else 'нет'}\n")
            else:
                self.scan_results.append({
                    "ip": ip,
                    "status": "offline",
                    "ports": [],
                    "time": "n/a"
                })
                self.output_text.insert("end", f"{ip}: оффлайн\n")
            
            self.output_text.see("end")
            self.app.update()
        
        self.progress_bar.set(1)
        self.progress_label.configure(text=f"сканирование завершено. онлайн хостов: {online_count}")
        self.update_status(f"готов. найдено {online_count} онлайн хостов")
        
        self.scan_button.configure(state="normal")
        self.save_button.configure(state="normal")
        
        self.output_text.insert("end", "-" * 50 + "\n")
        self.output_text.insert("end", f"итого: {total} хостов, онлайн: {online_count}\n")
    
    def ping_host(self, ip):
        try:
            if os.name == 'nt':
                result = subprocess.run(
                    ["ping", "-n", "1", "-w", "500", ip],
                    capture_output=True,
                    text=True,
                    encoding='cp866'
                )
            else:
                result = subprocess.run(
                    ["ping", "-c", "1", "-W", "1", ip],
                    capture_output=True,
                    text=True
                )
            return result.returncode == 0
        except:
            return False
    
    def scan_ports(self, ip):
        open_ports = []
        common_ports = [21, 22, 23, 25, 53, 80, 443, 3389, 8080]
        
        for port in common_ports:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(0.3)
                result = sock.connect_ex((ip, port))
                if result == 0:
                    open_ports.append(port)
                sock.close()
            except:
                pass
        
        return open_ports
    
    def save_results(self):
        if not self.scan_results:
            self.output_text.insert("end", "нет результатов для сохранения\n")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"scan_results_{timestamp}.txt"
        
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write("результаты сканирования сети\n")
                f.write(f"время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("="*50 + "\n\n")
                
                online_hosts = [r for r in self.scan_results if r["status"] == "online"]
                
                f.write(f"всего хостов: {len(self.scan_results)}\n")
                f.write(f"онлайн: {len(online_hosts)}\n")
                f.write(f"оффлайн: {len(self.scan_results) - len(online_hosts)}\n\n")
                
                f.write("детальные результаты:\n")
                f.write("-"*50 + "\n")
                
                for result in self.scan_results:
                    if result["status"] == "online":
                        ports_str = ", ".join(map(str, result["ports"])) if result["ports"] else "нет"
                        f.write(f"{result['ip']} | онлайн | порты: {ports_str}\n")
                    else:
                        f.write(f"{result['ip']} | оффлайн\n")
            
            self.output_text.insert("end", f"результаты сохранены в {filename}\n")
            self.update_status(f"сохранено в {filename}")
        except Exception as e:
            self.output_text.insert("end", f"ошибка сохранения: {e}\n")
    
    def update_status(self, text):
        self.status_label.configure(text=f"статус: {text}")
        self.app.update()
    
    def run(self):
        self.app.mainloop()

if __name__ == "__main__":
    app = scanner()
    app.run()