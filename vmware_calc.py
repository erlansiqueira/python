import sys
import csv
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QTextEdit, QListWidget,
                             QGridLayout, QGroupBox, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QDoubleValidator, QIntValidator
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class VMwareCalculator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calculadora de Consumo VMware")
        self.setGeometry(100, 100, 800, 800)  # Aumentado para caber dashboard
        self.vms = []  # Lista de VMs: (name, vcpu, ram, cpu_res, mem_res)
        self.initUI()

    def initUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Validadores
        double_validator = QDoubleValidator(bottom=0)
        int_validator = QIntValidator(bottom=0)

        # Grupo para inputs do cluster
        cluster_group = QGroupBox("Configuração do Cluster")
        cluster_layout = QGridLayout()

        self.total_cpu_input = QLineEdit()
        self.total_cpu_input.setValidator(double_validator)
        self.num_hosts_input = QLineEdit()
        self.num_hosts_input.setValidator(int_validator)
        self.freq_input = QLineEdit("2.5")
        self.freq_input.setValidator(double_validator)
        self.total_mem_input = QLineEdit()
        self.total_mem_input.setValidator(double_validator)
        self.processors_per_host_input = QLineEdit("2")  # Valor padrão exemplo
        self.processors_per_host_input.setValidator(int_validator)
        self.cores_per_processor_input = QLineEdit("16")  # Valor padrão exemplo
        self.cores_per_processor_input.setValidator(int_validator)

        cluster_layout.addWidget(QLabel("Capacidade total de CPU (GHz):"), 0, 0)
        cluster_layout.addWidget(self.total_cpu_input, 0, 1)
        cluster_layout.addWidget(QLabel("Número de hosts ESXI:"), 1, 0)
        cluster_layout.addWidget(self.num_hosts_input, 1, 1)
        cluster_layout.addWidget(QLabel("Frequência por core (GHz):"), 2, 0)
        cluster_layout.addWidget(self.freq_input, 2, 1)
        cluster_layout.addWidget(QLabel("Memória total do cluster (GB):"), 3, 0)
        cluster_layout.addWidget(self.total_mem_input, 3, 1)
        cluster_layout.addWidget(QLabel("Processadores por host:"), 4, 0)
        cluster_layout.addWidget(self.processors_per_host_input, 4, 1)
        cluster_layout.addWidget(QLabel("Núcleos por processador:"), 5, 0)
        cluster_layout.addWidget(self.cores_per_processor_input, 5, 1)

        cluster_group.setLayout(cluster_layout)
        main_layout.addWidget(cluster_group)

        # Grupo para VMs
        vm_group = QGroupBox("Adicionar/Editar VMs")
        vm_layout = QGridLayout()

        self.vm_name_input = QLineEdit()
        self.vcpu_input = QLineEdit()
        self.vcpu_input.setValidator(int_validator)
        self.ram_input = QLineEdit()
        self.ram_input.setValidator(double_validator)
        self.cpu_res_input = QLineEdit("0")
        self.cpu_res_input.setValidator(double_validator)
        self.mem_res_input = QLineEdit("0")
        self.mem_res_input.setValidator(double_validator)

        vm_layout.addWidget(QLabel("Nome da VM:"), 0, 0)
        vm_layout.addWidget(self.vm_name_input, 0, 1)
        vm_layout.addWidget(QLabel("vCPU:"), 0, 2)
        vm_layout.addWidget(self.vcpu_input, 0, 3)
        vm_layout.addWidget(QLabel("RAM (GB):"), 1, 0)
        vm_layout.addWidget(self.ram_input, 1, 1)
        vm_layout.addWidget(QLabel("Reserva CPU (MHz):"), 1, 2)
        vm_layout.addWidget(self.cpu_res_input, 1, 3)
        vm_layout.addWidget(QLabel("Reserva Mem (MB):"), 2, 0)
        vm_layout.addWidget(self.mem_res_input, 2, 1)

        self.add_vm_button = QPushButton("Adicionar VM")
        self.add_vm_button.clicked.connect(self.add_vm)
        vm_layout.addWidget(self.add_vm_button, 0, 4, 3, 1)

        self.edit_vm_button = QPushButton("Editar VM")
        self.edit_vm_button.clicked.connect(self.edit_vm)
        vm_layout.addWidget(self.edit_vm_button, 0, 5, 3, 1)

        self.delete_vm_button = QPushButton("Remover VM")
        self.delete_vm_button.clicked.connect(self.delete_vm)
        vm_layout.addWidget(self.delete_vm_button, 0, 6, 3, 1)

        self.vm_list = QListWidget()
        self.vm_list.itemSelectionChanged.connect(self.load_selected_vm)
        vm_layout.addWidget(self.vm_list, 3, 0, 1, 7)

        vm_group.setLayout(vm_layout)
        main_layout.addWidget(vm_group)

        # Grupo para resultados textuais
        result_group = QGroupBox("Resultados")
        result_layout = QVBoxLayout()

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        result_layout.addWidget(self.result_text)

        result_group.setLayout(result_layout)
        main_layout.addWidget(result_group)

        # Grupo para dashboard (visualizações)
        dashboard_group = QGroupBox("Dashboard")
        dashboard_layout = QVBoxLayout()

        self.figure = Figure(figsize=(5, 7), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        dashboard_layout.addWidget(self.canvas)

        dashboard_group.setLayout(dashboard_layout)
        main_layout.addWidget(dashboard_group)

        # Botões de ação
        buttons_layout = QHBoxLayout()
        self.calc_button = QPushButton("Calcular")
        self.calc_button.clicked.connect(self.calculate)
        buttons_layout.addWidget(self.calc_button)

        self.export_button = QPushButton("Exportar Resultados")
        self.export_button.clicked.connect(self.export_results)
        buttons_layout.addWidget(self.export_button)

        main_layout.addLayout(buttons_layout)

    def estimate_overhead(self, vcpu, ram):
        """Estima memória overhead em MB com base em vCPU e RAM."""
        return 20 + (vcpu * 10) + (ram * 0.5)  # Aproximação simples

    def add_vm(self):
        self.save_or_add_vm(is_edit=False)

    def edit_vm(self):
        self.save_or_add_vm(is_edit=True)

    def save_or_add_vm(self, is_edit):
        try:
            name = self.vm_name_input.text().strip()
            if not name:
                raise ValueError("Nome da VM é obrigatório.")
            vcpu = int(self.vcpu_input.text())
            ram = float(self.ram_input.text())
            cpu_res = float(self.cpu_res_input.text())
            mem_res = float(self.mem_res_input.text())

            vm_data = (name, vcpu, ram, cpu_res, mem_res)

            selected_items = self.vm_list.selectedItems()
            if is_edit and selected_items:
                index = self.vm_list.row(selected_items[0])
                self.vms[index] = vm_data
                self.vm_list.takeItem(index)
                self.vm_list.insertItem(index, self.format_vm_list_item(vm_data))
            else:
                self.vms.append(vm_data)
                self.vm_list.addItem(self.format_vm_list_item(vm_data))

            self.clear_vm_inputs()
        except ValueError as e:
            QMessageBox.warning(self, "Erro", f"Erro: {str(e)} Insira valores válidos.")

    def delete_vm(self):
        selected_items = self.vm_list.selectedItems()
        if selected_items:
            index = self.vm_list.row(selected_items[0])
            del self.vms[index]
            self.vm_list.takeItem(index)
            self.clear_vm_inputs()

    def load_selected_vm(self):
        selected_items = self.vm_list.selectedItems()
        if selected_items:
            index = self.vm_list.row(selected_items[0])
            name, vcpu, ram, cpu_res, mem_res = self.vms[index]
            self.vm_name_input.setText(name)
            self.vcpu_input.setText(str(vcpu))
            self.ram_input.setText(str(ram))
            self.cpu_res_input.setText(str(cpu_res))
            self.mem_res_input.setText(str(mem_res))

    def clear_vm_inputs(self):
        self.vm_name_input.clear()
        self.vcpu_input.clear()
        self.ram_input.clear()
        self.cpu_res_input.setText("0")
        self.mem_res_input.setText("0")
        self.vm_list.clearSelection()

    def format_vm_list_item(self, vm_data):
        name, vcpu, ram, cpu_res, mem_res = vm_data
        return f"{name}: vCPU={vcpu}, RAM={ram} GB, CPU Res={cpu_res} MHz, Mem Res={mem_res} MB"

    def calculate(self):
        self.result_text.clear()
        try:
            total_cpu_ghz = float(self.total_cpu_input.text())
            num_hosts = int(self.num_hosts_input.text())
            freq = float(self.freq_input.text())
            total_mem = float(self.total_mem_input.text())
            processors_per_host = int(self.processors_per_host_input.text() or 0)
            cores_per_processor = int(self.cores_per_processor_input.text() or 0)

            if num_hosts < 1:
                raise ValueError("Número de hosts deve ser maior que 0")

            # Calcular total de núcleos físicos dinamicamente
            if processors_per_host > 0 and cores_per_processor > 0:
                total_cores = num_hosts * processors_per_host * cores_per_processor
            else:
                # Fallback para derivação aproximada
                total_cores = total_cpu_ghz / freq if freq > 0 else 0

            # Calcular consumo total e por VM
            vm_usages = []
            total_vcpu = 0
            total_cpu_res = 0
            total_ram = 0
            total_mem_res = 0
            total_overhead = 0

            for name, vcpu, ram, cpu_res, mem_res in self.vms:
                overhead = self.estimate_overhead(vcpu, ram) / 1024  # MB to GB
                cpu_used = (cpu_res / 1000) if cpu_res > 0 else vcpu * freq
                mem_used = (mem_res / 1024) + overhead if mem_res > 0 else ram + overhead
                vm_usages.append((name, cpu_used, mem_used))

                total_vcpu += vcpu
                total_cpu_res += cpu_res / 1000
                total_ram += ram
                total_mem_res += mem_res / 1024
                total_overhead += overhead

            total_cpu_used = total_cpu_res if total_cpu_res > 0 else total_vcpu * freq
            total_mem_used = total_mem_res + total_overhead if total_mem_res > 0 else total_ram + total_overhead

            vcpu_core_ratio = total_vcpu / total_cores if total_cores > 0 else float('inf')

            # Verificar excedentes
            cpu_exceeded = max(0, total_cpu_used - total_cpu_ghz)
            mem_exceeded = max(0, total_mem_used - total_mem)

            # Percentuais para dashboard
            cpu_usage_pct = min(100, (total_cpu_used / total_cpu_ghz * 100) if total_cpu_ghz > 0 else 0)
            mem_usage_pct = min(100, (total_mem_used / total_mem * 100) if total_mem > 0 else 0)

            # Top VMs por CPU e Mem
            top_cpu_vms = sorted(vm_usages, key=lambda x: x[1], reverse=True)[:5]
            top_mem_vms = sorted(vm_usages, key=lambda x: x[2], reverse=True)[:5]

            # Resultados textuais
            result = f"Número de VMs: {len(self.vms)}\n"
            result += f"Total vCPUs alocados: {total_vcpu}\n"
            result += f"Total CPU usado: {total_cpu_used:.2f} GHz ({cpu_usage_pct:.1f}%)\n"
            result += f"Total RAM alocado: {total_ram:.2f} GB\n"
            result += f"Overhead de memória: {total_overhead:.2f} GB\n"
            result += f"Total memória usada: {total_mem_used:.2f} GB ({mem_usage_pct:.1f}%)\n"
            result += f"Capacidade CPU do cluster: {total_cpu_ghz:.2f} GHz\n"
            result += f"Capacidade memória do cluster: {total_mem:.2f} GB\n"
            result += f"Total núcleos físicos: {total_cores:.0f}\n"
            result += f"Ratio vCPU:Core: {vcpu_core_ratio:.2f}:1\n"

            if vcpu_core_ratio > 2:
                result += "<b style='color: orange;'>Aviso: Ratio vCPU:Core acima de 2:1 pode degradar desempenho.</b>\n"

            if cpu_exceeded > 0 or mem_exceeded > 0:
                result += "<b style='color: red;'>Erro: VMs excedem capacidade do cluster!</b>\n"
                if cpu_exceeded > 0:
                    result += f"<b>CPU ultrapassado: {cpu_exceeded:.2f} GHz</b>\n"
                if mem_exceeded > 0:
                    result += f"<b>Memória ultrapassada: {mem_exceeded:.2f} GB</b>\n"
            else:
                result += "<b style='color: green;'>OK: VMs dentro da capacidade do cluster.</b>\n"

            self.result_text.setHtml(result)

            # Armazenar para export
            self.last_results = {
                'cluster': {
                    'total_cpu_ghz': total_cpu_ghz,
                    'num_hosts': num_hosts,
                    'freq': freq,
                    'total_mem': total_mem,
                    'processors_per_host': processors_per_host,
                    'cores_per_processor': cores_per_processor,
                    'total_cores': total_cores
                },
                'vms': self.vms,
                'calculations': {
                    'total_vcpu': total_vcpu,
                    'total_cpu_used': total_cpu_used,
                    'total_ram': total_ram,
                    'total_overhead': total_overhead,
                    'total_mem_used': total_mem_used,
                    'vcpu_core_ratio': vcpu_core_ratio,
                    'cpu_exceeded': cpu_exceeded,
                    'mem_exceeded': mem_exceeded,
                    'cpu_usage_pct': cpu_usage_pct,
                    'mem_usage_pct': mem_usage_pct
                }
            }

            # Atualizar dashboard com Matplotlib
            self.update_dashboard(cpu_usage_pct, mem_usage_pct, vcpu_core_ratio, top_cpu_vms, top_mem_vms)

        except ValueError as e:
            self.result_text.setText(f"Erro nos dados de entrada: {str(e)}")
        except Exception as e:
            self.result_text.setText(f"Erro: {str(e)}")

    def update_dashboard(self, cpu_usage_pct, mem_usage_pct, vcpu_core_ratio, top_cpu_vms, top_mem_vms):
        self.figure.clear()

        # Layout ajustado para mais plots
        ax1 = self.figure.add_subplot(321)  # Pizza CPU
        ax2 = self.figure.add_subplot(322)  # Pizza Memória
        ax3 = self.figure.add_subplot(323)  # Barra Ratio
        ax4 = self.figure.add_subplot(325)  # Top CPU VMs
        ax5 = self.figure.add_subplot(326)  # Top Mem VMs

        # Pizza CPU
        labels = ['Usado', 'Livre']
        sizes = [cpu_usage_pct, 100 - cpu_usage_pct]
        colors = ['#ff9999', '#66b3ff']
        ax1.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
        ax1.axis('equal')
        ax1.set_title('Uso de CPU')

        # Pizza Memória
        sizes = [mem_usage_pct, 100 - mem_usage_pct]
        ax2.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
        ax2.axis('equal')
        ax2.set_title('Uso de Memória')

        # Barra para Ratio vCPU:Core
        ax3.barh(['Ratio vCPU:Core'], [vcpu_core_ratio], color='orange' if vcpu_core_ratio > 2 else 'green')
        ax3.axvline(x=2, color='red', linestyle='--', label='Threshold 2:1')
        ax3.set_xlim(0, max(3, vcpu_core_ratio + 1))
        ax3.set_title('Ratio vCPU:Core')
        ax3.legend()

        # Top VMs por CPU
        if top_cpu_vms:
            names = [vm[0] for vm in top_cpu_vms]
            usages = [vm[1] for vm in top_cpu_vms]
            ax4.barh(names, usages, color='red')
            ax4.set_title('Top VMs por Uso de CPU (GHz)')
            ax4.invert_yaxis()

        # Top VMs por Mem
        if top_mem_vms:
            names = [vm[0] for vm in top_mem_vms]
            usages = [vm[2] for vm in top_mem_vms]
            ax5.barh(names, usages, color='blue')
            ax5.set_title('Top VMs por Uso de Memória (GB)')
            ax5.invert_yaxis()

        self.figure.tight_layout()
        self.canvas.draw()

    def export_results(self):
        if not hasattr(self, 'last_results'):
            self.result_text.setText("Erro: Calcule os resultados primeiro.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Salvar Resultados", "", "CSV Files (*.csv)")
        if not file_path:
            return

        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)

                # Cabeçalhos e dados do cluster
                writer.writerow(["Seção", "Item", "Valor"])
                writer.writerow(
                    ["Cluster", "Capacidade total CPU (GHz)", self.last_results['cluster']['total_cpu_ghz']])
                writer.writerow(["Cluster", "Número de hosts", self.last_results['cluster']['num_hosts']])
                writer.writerow(["Cluster", "Frequência por core (GHz)", self.last_results['cluster']['freq']])
                writer.writerow(["Cluster", "Memória total (GB)", self.last_results['cluster']['total_mem']])
                writer.writerow(
                    ["Cluster", "Processadores por host", self.last_results['cluster']['processors_per_host']])
                writer.writerow(
                    ["Cluster", "Núcleos por processador", self.last_results['cluster']['cores_per_processor']])
                writer.writerow(["Cluster", "Total núcleos físicos", self.last_results['cluster']['total_cores']])

                # VMs
                writer.writerow([])
                writer.writerow(["VMs"])
                writer.writerow(["Index", "Nome", "vCPU", "RAM (GB)", "Reserva CPU (MHz)", "Reserva Mem (MB)"])
                for i, (name, vcpu, ram, cpu_res, mem_res) in enumerate(self.last_results['vms'], 1):
                    writer.writerow([i, name, vcpu, ram, cpu_res, mem_res])

                # Cálculos
                writer.writerow([])
                writer.writerow(["Cálculos"])
                writer.writerow(["Item", "Valor"])
                writer.writerow(["Número de VMs", len(self.last_results['vms'])])
                writer.writerow(["Total vCPUs alocados", self.last_results['calculations']['total_vcpu']])
                writer.writerow(["Total CPU usado (GHz)", self.last_results['calculations']['total_cpu_used']])
                writer.writerow(["Total RAM alocado (GB)", self.last_results['calculations']['total_ram']])
                writer.writerow(["Overhead de memória (GB)", self.last_results['calculations']['total_overhead']])
                writer.writerow(["Total memória usada (GB)", self.last_results['calculations']['total_mem_used']])
                writer.writerow(["Ratio vCPU:Core", self.last_results['calculations']['vcpu_core_ratio']])
                writer.writerow(["CPU ultrapassado (GHz)", self.last_results['calculations']['cpu_exceeded']])
                writer.writerow(["Memória ultrapassada (GB)", self.last_results['calculations']['mem_exceeded']])
                writer.writerow(["Uso CPU (%)", self.last_results['calculations']['cpu_usage_pct']])
                writer.writerow(["Uso Memória (%)", self.last_results['calculations']['mem_usage_pct']])

            self.result_text.append("<b>Resultados exportados com sucesso para CSV!</b>")
        except Exception as e:
            self.result_text.setText(f"Erro ao exportar: {str(e)}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = VMwareCalculator()
    window.show()
    sys.exit(app.exec_())
