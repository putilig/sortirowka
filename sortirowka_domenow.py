import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
from pathlib import Path
import threading
import re
from collections import defaultdict

class EmailSorterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Email Sorter - Сортировщик Email")
        self.root.geometry("800x600")
        
        self.emails = []
        self.domains = defaultdict(list)
        self.is_running = False
        self.stop_flag = False
        
        self.create_widgets()
        
    def create_widgets(self):
        # Фрейм для выбора папки
        input_frame = tk.LabelFrame(self.root, text="Входная папка", padx=10, pady=10)
        input_frame.pack(padx=10, pady=10, fill="x")
        
        self.path_entry = tk.Entry(input_frame, width=50)
        self.path_entry.pack(side=tk.LEFT, padx=5)
        
        browse_btn = tk.Button(input_frame, text="Выбрать папку", command=self.browse_folder)
        browse_btn.pack(side=tk.LEFT, padx=5)
        
        # Фрейм для кнопок управления
        control_frame = tk.Frame(self.root, padx=10, pady=10)
        control_frame.pack(fill="x")
        
        self.start_btn = tk.Button(control_frame, text="Старт", command=self.start_sorting, 
                                   bg="green", fg="white", width=10)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = tk.Button(control_frame, text="Стоп", command=self.stop_sorting, 
                                  bg="red", fg="white", width=10, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.remove_duplicates_btn = tk.Button(control_frame, text="Удалить дубликаты", 
                                               command=self.remove_duplicates, width=15)
        self.remove_duplicates_btn.pack(side=tk.LEFT, padx=5)
        
        self.collect_btn = tk.Button(control_frame, text="Собрать", command=self.collect_domains, 
                                     bg="blue", fg="white", width=10)
        self.collect_btn.pack(side=tk.LEFT, padx=5)
        
        self.download_btn = tk.Button(control_frame, text="Скачать", command=self.download_results, 
                                      width=10)
        self.download_btn.pack(side=tk.LEFT, padx=5)
        
        self.clear_btn = tk.Button(control_frame, text="Очистить", command=self.clear_all, 
                                   width=10)
        self.clear_btn.pack(side=tk.LEFT, padx=5)
        
        # Фрейм статистики
        stats_frame = tk.LabelFrame(self.root, text="Статистика в реальном времени", 
                                    padx=10, pady=10)
        stats_frame.pack(padx=10, pady=10, fill="both", expand=True)
        
        # Создаем таблицу статистики
        stats_grid = tk.Frame(stats_frame)
        stats_grid.pack(fill="both", expand=True)
        
        labels = ["Внесено аккаунтов:", "Отсортировано:", "Дубликатов:", 
                  "Осталось:", "Количество доменов:"]
        self.stat_values = {}
        
        for i, label in enumerate(labels):
            tk.Label(stats_grid, text=label, font=("Arial", 10, "bold")).grid(
                row=i, column=0, sticky="w", padx=5, pady=5)
            value_label = tk.Label(stats_grid, text="0", font=("Arial", 10))
            value_label.grid(row=i, column=1, sticky="w", padx=5, pady=5)
            self.stat_values[label] = value_label
        
        # Прогресс бар
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(padx=10, pady=5, fill="x")
        
        # Консоль логов
        log_frame = tk.LabelFrame(self.root, text="Логи", padx=10, pady=10)
        log_frame.pack(padx=10, pady=10, fill="both", expand=True)
        
        self.log_text = tk.Text(log_frame, height=8, state=tk.DISABLED)
        self.log_text.pack(fill="both", expand=True)
        
        scrollbar = tk.Scrollbar(self.log_text)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.log_text.yview)
    
    def log(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def update_stats(self, loaded=None, sorted_count=None, duplicates=None, 
                    remaining=None, domain_count=None):
        if loaded is not None:
            self.stat_values["Внесено аккаунтов:"].config(text=str(loaded))
        if sorted_count is not None:
            self.stat_values["Отсортировано:"].config(text=str(sorted_count))
        if duplicates is not None:
            self.stat_values["Дубликатов:"].config(text=str(duplicates))
        if remaining is not None:
            self.stat_values["Осталось:"].config(text=str(remaining))
        if domain_count is not None:
            self.stat_values["Количество доменов:"].config(text=str(domain_count))
    
    def browse_folder(self):
        folder = filedialog.askdirectory(title="Выберите папку с файлами")
        if folder:
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, folder)
            self.log(f"Выбрана папка: {folder}")
    
    def extract_emails(self, text):
        # Регулярное выражение для email
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        return re.findall(email_pattern, text)
    
    def clean_email(self, email):
        # Очистка email от лишних символов
        email = email.lower().strip()
        # Удаляем все, что не относится к email
        email = re.sub(r'[^a-z0-9._%+-@]', '', email)
        return email
    
    def start_sorting(self):
        folder_path = self.path_entry.get()
        if not folder_path or not os.path.exists(folder_path):
            messagebox.showerror("Ошибка", "Пожалуйста, выберите корректную папку")
            return
        
        self.is_running = True
        self.stop_flag = False
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.progress.start()
        
        # Запускаем сортировку в отдельном потоке
        thread = threading.Thread(target=self.sort_emails, args=(folder_path,))
        thread.daemon = True
        thread.start()
    
    def sort_emails(self, folder_path):
        try:
            self.emails = []
            self.domains = defaultdict(list)
            
            # Читаем все файлы из папки
            files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
            self.log(f"Найдено файлов: {len(files)}")
            
            for filename in files:
                if self.stop_flag:
                    self.log("Остановлено пользователем")
                    break
                
                file_path = os.path.join(folder_path, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        emails = self.extract_emails(content)
                        
                        for email in emails:
                            cleaned_email = self.clean_email(email)
                            if '@' in cleaned_email:
                                self.emails.append(cleaned_email)
                                
                                # Извлекаем домен
                                domain = cleaned_email.split('@')[1]
                                self.domains[domain].append(cleaned_email)
                        
                        self.log(f"Обработан файл: {filename} - найдено {len(emails)} email")
                except Exception as e:
                    self.log(f"Ошибка при чтении файла {filename}: {str(e)}")
            
            # Обновляем статистику
            total_emails = len(self.emails)
            domain_count = len(self.domains)
            
            self.update_stats(loaded=total_emails, sorted_count=total_emails, 
                            domain_count=domain_count)
            
            self.log(f"Сортировка завершена! Всего email: {total_emails}, Доменов: {domain_count}")
            
        except Exception as e:
            self.log(f"Ошибка: {str(e)}")
            messagebox.showerror("Ошибка", str(e))
        finally:
            self.is_running = False
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.progress.stop()
    
    def stop_sorting(self):
        self.stop_flag = True
        self.log("Остановка процесса...")
    
    def remove_duplicates(self):
        if not self.emails:
            messagebox.showwarning("Внимание", "Сначала загрузите и отсортируйте файлы")
            return
        
        original_count = len(self.emails)
        self.emails = list(set(self.emails))
        duplicates = original_count - len(self.emails)
        
        # Пересортировываем по доменам
        self.domains = defaultdict(list)
        for email in self.emails:
            domain = email.split('@')[1]
            self.domains[domain].append(email)
        
        self.update_stats(sorted_count=len(self.emails), duplicates=duplicates, 
                         domain_count=len(self.domains))
        self.log(f"Удалено дубликатов: {duplicates}")
        messagebox.showinfo("Успех", f"Удалено дубликатов: {duplicates}")
    
    def collect_domains(self):
        if not self.domains:
            messagebox.showwarning("Внимание", "Сначала загрузите и отсортируйте файлы")
            return
        
        # Создаем окно выбора доменов
        collect_window = tk.Toplevel(self.root)
        collect_window.title("Выберите домены")
        collect_window.geometry("400x500")
        
        tk.Label(collect_window, text="Выберите домены для сохранения:", 
                font=("Arial", 12, "bold")).pack(pady=10)
        
        # Создаем фрейм со скроллбаром
        canvas = tk.Canvas(collect_window)
        scrollbar = tk.Scrollbar(collect_window, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Чекбоксы для доменов
        domain_vars = {}
        for domain in sorted(self.domains.keys()):
            var = tk.BooleanVar(value=True)
            count = len(self.domains[domain])
            cb = tk.Checkbutton(scrollable_frame, text=f"{domain} ({count} email)", 
                               variable=var)
            cb.pack(anchor="w", padx=20, pady=2)
            domain_vars[domain] = var
        
        canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y")
        
        # Кнопка сохранения
        def save_selected():
            selected_domains = [domain for domain, var in domain_vars.items() if var.get()]
            if not selected_domains:
                messagebox.showwarning("Внимание", "Выберите хотя бы один домен")
                return
            
            self.save_domains_to_desktop(selected_domains)
            collect_window.destroy()
        
        tk.Button(collect_window, text="Сохранить выбранные", command=save_selected,
                 bg="green", fg="white").pack(pady=10)
    
    def save_domains_to_desktop(self, selected_domains):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        output_folder = os.path.join(desktop, "Sorted_Emails")
        
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
        
        for domain in selected_domains:
            domain_file = os.path.join(output_folder, f"{domain}.txt")
            with open(domain_file, 'w', encoding='utf-8') as f:
                for email in self.domains[domain]:
                    f.write(email + "\n")
            self.log(f"Сохранен домен: {domain} ({len(self.domains[domain])} email)")
        
        messagebox.showinfo("Успех", f"Домены сохранены в папку:\n{output_folder}")
        self.log(f"Все выбранные домены сохранены на рабочий стол")
    
    def download_results(self):
        if not self.domains:
            messagebox.showwarning("Внимание", "Нет данных для сохранения")
            return
        
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        output_folder = os.path.join(desktop, "All_Sorted_Emails")
        
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
        
        for domain, emails in self.domains.items():
            domain_file = os.path.join(output_folder, f"{domain}.txt")
            with open(domain_file, 'w', encoding='utf-8') as f:
                for email in emails:
                    f.write(email + "\n")
        
        messagebox.showinfo("Успех", f"Все домены сохранены в папку:\n{output_folder}")
        self.log(f"Все домены сохранены на рабочий стол в папку: {output_folder}")
    
    def clear_all(self):
        self.emails = []
        self.domains = defaultdict(list)
        self.path_entry.delete(0, tk.END)
        self.update_stats(loaded=0, sorted_count=0, duplicates=0, remaining=0, domain_count=0)
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.log("Все данные очищены")

if __name__ == "__main__":
    root = tk.Tk()
    app = EmailSorterApp(root)
    root.mainloop()
