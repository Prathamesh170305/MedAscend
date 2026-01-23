from fpdf import FPDF
import os

# ==========================================
# 1. CONFIGURATION
# ==========================================
FONT_PATH = "PatrickHand-Regular.ttf"

class ElegantNotes(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font('Arial', 'I', 8)
            self.set_text_color(150, 150, 150)
            self.cell(0, 10, 'Indian Legal System - Ultimate Revise Mode', 0, 0, 'R')
            self.ln(8)

    def footer(self):
        self.set_y(-12)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    def draw_notebook_lines(self):
        # Creates the aesthetic of a lined notebook
        self.set_draw_color(225, 235, 250) # Pale Blue
        self.set_line_width(0.1)
        for y in range(20, 290, 8): 
            self.line(5, y, 205, y)

    def check_space(self, height_needed):
        if self.get_y() + height_needed > 280:
            self.add_page()
            self.draw_notebook_lines()

    def section_header(self, title):
        self.check_space(15)
        self.ln(2)
        
        # Switch to Arial if custom font fails, else Handwriting
        font = 'Handwriting' if self.has_custom_font else 'Arial'
        style = '' if self.has_custom_font else 'B'
        
        self.set_font(font, style, 16)
        self.set_text_color(0, 51, 102) # Navy Blue
        self.set_fill_color(225, 240, 255) # Light Blue Highlight
        self.set_draw_color(0, 51, 102)
        
        self.cell(0, 10, f"  {self.safe_str(title)}", 1, 1, 'L', fill=True)
        self.ln(2)

    def add_table(self, data, col_widths=None, bold_headers=False):
        if not data: return
        
        self.check_space(10)
        
        font = 'Handwriting' if self.has_custom_font else 'Arial'
        self.set_font(font, '', 11)
        self.set_text_color(0, 0, 0)
        self.set_draw_color(100, 100, 100)
        self.set_line_width(0.2)

        if not col_widths:
            page_width = self.w - 20
            col_widths = [page_width / len(data[0])] * len(data[0])

        for row_idx, row in enumerate(data):
            max_lines = 1
            # Calculate height
            for i, cell_text in enumerate(row):
                # split_only works differently in old FPDF, using simple estimation here to be safe
                text_len = len(str(cell_text))
                est_lines = int(text_len / (col_widths[i] / 2)) + 1 
                max_lines = max(max_lines, est_lines)
            
            row_height = max_lines * 5
            self.check_space(row_height)

            if bold_headers and row_idx == 0:
                self.set_fill_color(240, 240, 240)
                # Fake bold for handwriting
                self.set_font(font, 'B' if not self.has_custom_font else '', 11)
            else:
                self.set_fill_color(255, 255, 255)
                self.set_font(font, '', 11)

            x_start = self.get_x()
            y_start = self.get_y()
            
            for i, cell_text in enumerate(row):
                self.set_xy(x_start, y_start)
                self.multi_cell(col_widths[i], 5, self.safe_str(str(cell_text)), border=1, fill=(bold_headers and row_idx==0))
                x_start += col_widths[i]
            
            self.set_xy(10, y_start + row_height)

        self.ln(2)

    def add_highlight_box(self, text, type="MEMO"):
        # Estimate height
        lines_count = text.count('\n') + (len(text) / 80) + 1
        height = lines_count * 6
        self.check_space(height)

        font = 'Handwriting' if self.has_custom_font else 'Arial'
        self.set_font(font, '', 11)
        
        if type == "TRAP":
            self.set_fill_color(255, 235, 235) 
            self.set_text_color(150, 0, 0)     
            prefix = "TRAP: " # Using text instead of emoji to prevent crash
        else:
            self.set_fill_color(255, 255, 204) 
            self.set_text_color(0, 0, 0)       
            prefix = "MEMO: "

        self.multi_cell(0, 6, self.safe_str(prefix + text), border=1, fill=True)
        self.ln(2)

    def safe_str(self, text):
        # CRASH FIX: Aggressively replace characters that confuse the old FPDF library
        replacements = {
            '\u2018': "'", '\u2019': "'",  # Smart quotes
            '\u201c': '"', '\u201d': '"',  # Smart double quotes
            '\u2013': '-', '\u2014': '-',  # Dashes
            '\u2022': '-', '\u25cf': '-',  # Bullets
            '\u2026': '...',               # Ellipsis
            '\u00a0': ' ',                 # Non-breaking space
            '⚠️': '[!]', '💡': '[*]', '✔': '[v]', '✘': '[x]', # Emojis
            '→': '->', '≤': '<=', '≥': '>='
        }
        for char, repl in replacements.items():
            text = text.replace(char, repl)
        
        # If no custom font, strip to latin-1
        if not self.has_custom_font:
             return text.encode('latin-1', 'replace').decode('latin-1')
        
        return text

# ==========================================
# 2. DATA CONTENT 
# ==========================================

# Block 1
data_b1 = [
    ["Forensic Medicine", "Medical knowledge for LEGAL purposes (e.g., Legal Aid)"],
    ["Medical Jurisprudence", "Legal responsibilities of DOCTOR (e.g. Negligence)"],
    ["Forensic Pathology", "Study of VIOLENCE on body (Death)"],
    ["Medical Ethics", "MORAL principles (Self-imposed)"],
    ["Medical Etiquette", "Conventional COURTESY (Colleagues)"]
]

# Block 2
data_b2 = [
    ["1. IPC (1860) / BNS", "DEFINES offences & PUNISHMENTS"],
    ["2. CrPC (1973) / BNSS", "MECHANISM for trial/investigation"],
    ["3. IEA (1872) / BSA", "EVIDENCE (Collection, use)"]
]

# Block 3
data_b3 = [
    ["Cognizable", "Arrest WITHOUT warrant (*)"],
    ["Non-Cognizable", "Arrest WITH warrant only"],
    ["Warrant Case", "> 2 YEARS imprisonment / Death (*)"],
    ["Summons Case", "<= 2 YEARS imprisonment"],
    ["Compoundable", "Can COMPROMISE (Minor offences)"],
    ["Non-Compoundable", "NO compromise (Serious crimes)"]
]

# Block 4
data_b4 = [
    ["Sessions Court", "Any sentence (Death needs HC confirm)"],
    ["Asst. Sessions", "Up to 10 YEARS / Unlimited fine"],
    ["CJM", "7 YEARS / Unlimited fine (*)"],
    ["I Class JM", "3 YEARS / 10,000 fine (*)"],
    ["II Class JM", "1 YEAR / 5,000 fine (*)"]
]

# Block 5
data_b5 = [
    ["Police Inquest (S.174)", "Most common (I.O. conducts)"],
    ["Magistrate's Inquest (S.176)", "Serious custody/dowry cases (*)"]
]
data_b5_mandatory = [
    ["P - Police Custody death", "P - Prison death"],
    ["R - Rape in custody", "D - Dowry deaths (*)"],
    ["E - Exhumation (*)", ""]
]

# Block 6
data_b6 = [
    ["Definition", "Compels attendance under PENALTY"],
    ["Subpoena Duces Tecum", "Bring DOCUMENTS"],
    ["Priority Rules", "1. Criminal > Civil (*)\n2. Higher > Lower (*)\n3. First > Second"],
    ["Conduct Money", "Civil: Paid NOW (*) | Criminal: Paid LATER"]
]

# Block 7
data_b7 = [
    ["Documentary", "Medical Certificates, Reports"],
    ["Oral", "Direct (S.60 IEA) - MUST be direct"],
    ["Dying Declaration", "Magistrate > Doctor > Police\nNO Oath | NO Cross-exam\nAdmissible in Civil & Criminal (*)"]
]

# Block 8
data_b8 = [
    ["Common Witness", "Facts OBSERVED (First-hand)"],
    ["Expert Witness", "Gives OPINION (Technical) (*) (S.45 IEA)"],
    ["Hostile Witness", "Conceals truth/Gives false evidence (S.191 IPC)"],
    ["Perjury (S.193)", "7 YEARS imprisonment (*)"]
]

# Block 9
data_b9 = [
    ["1. Oath", "Truth, whole truth..."],
    ["2. Exam-in-Chief", "Own lawyer (No leading Qs)"],
    ["3. Cross-Exam", "Opposite lawyer (Leading Qs OK *)"],
    ["4. Re-Exam", "Own lawyer (Clarify cross)"],
    ["Leading Qs", "Allowed in CROSS-EXAM ONLY (***)"]
]

# Block 10
data_b10 = [
    ["1. Death", "2. Imprisonment for Life"],
    ["3. Imprisonment", "4. Forfeiture of Property"],
    ["5. Fine", ""]
]

# Numbers
data_numbers = [
    ["IPC: 1860 | IEA: 1872 | CrPC: 1973", "CJM Prison: 7 Years (*)"],
    ["I Class Fine: 10,000 (*)", "II Class Fine: 5,000 (*)"],
    ["S.174 CrPC: Police Inquest", "S.176 CrPC: Magistrate Inquest"],
    ["S.174 IPC: Non-attendance", "S.193 IPC: Perjury (7 yrs)"],
    ["Civil Proof: Balance of Prob", "Criminal Proof: Beyond Doubt"],
    ["Juvenile Age: < 18 Years", ""]
]

# Mnemonics
mnemonics_list = """- 'IPE' = I Prove Everything (IPC, CrPC, IEA)
- 'CAN' = Cognizable Arrest No warrant
- 'WARRANT WORSE' = > 2 yrs crimes
- 'SHSM' = Supreme, High, Sessions, Magistrate
- '7-3-1' = CJM 7yrs | I Class 3yrs | II Class 1yr
- 'PPRDE' = Police, Prison, Rape, Dowry, Exhumation
- 'MVP' = Magistrate > Village > Police (DD Recording)
- 'CEH' = Common, Expert, Hostile
- 'OECR' = Oath, Exam-in-Chief, Cross, Re-exam
- 'DILFF' = Death, Imprisonment Life, Imp, Forfeiture, Fine"""

# Traps
traps_list = """- Medical evidence is CORROBORATIVE, not Proof.
- Coroner's Inquest is NOT in India (Only Police & Magistrate).
- Dying Declaration needs NO Oath and NO Cross-exam.
- Leading Questions allowed in CROSS-EXAMINATION only (*).
- Magistrate Inquest is S.176 (Not 174).
- Police Inquest is S.174 (Not 176).
- Primary Evidence = Original | Secondary = Copy."""

# Comparisons
data_compare = [
    ["Police Inquest", "S.174 CrPC | S.I. | 2 Panchas"],
    ["Magistrate Inquest", "S.176 CrPC | Exec Magistrate | Serious (*)"],
    ["Cognizable", "Arrest WITHOUT warrant | Serious"],
    ["Non-Cognizable", "Arrest WITH warrant | Minor"],
    ["Exam-in-Chief", "Own lawyer | No leading Qs"],
    ["Cross-Exam", "Opposite lawyer | Leading Qs OK (*)"]
]

# Rapid Fire
data_rapid = [
    ["Defines offences?", "IPC (or BNS)"],
    ["Mechanism for trial?", "CrPC (or BNSS)"],
    ["Arrest w/o warrant?", "Cognizable (*)"],
    ["Warrant case punish?", "> 2 Yrs / Death"],
    ["Death confirmed by?", "High Court (*)"],
    ["CJM max prison?", "7 years (*)"],
    ["Dowry Inquest?", "Magistrate (*)"],
    ["Subpoena Priority?", "Criminal > Civil"],
    ["Who records DD best?", "Magistrate (*)"],
    ["Leading Qs allowed?", "Cross-Exam ONLY (*)"],
    ["Juvenile Age?", "< 18 Years"]
]

# ==========================================
# 3. GENERATION
# ==========================================

pdf = ElegantNotes()
pdf.set_auto_page_break(auto=False) 
pdf.set_margins(10, 10, 10)

# Check Font
if os.path.exists(FONT_PATH):
    # Old FPDF sometimes struggles with 'uni=True' on certain tables
    # We use a try-except block just in case, but safe_str should fix it.
    try:
        pdf.add_font('Handwriting', '', FONT_PATH, uni=True)
        pdf.add_font('Handwriting', 'B', FONT_PATH, uni=True)
        pdf.has_custom_font = True
        print("Font loaded.")
    except Exception as e:
        print(f"Font load error: {e}. Falling back to Arial.")
        pdf.has_custom_font = False
else:
    print("Handwriting font not found. Using Standard.")
    pdf.has_custom_font = False

# --- COVER ---
pdf.add_page()
pdf.draw_notebook_lines()
pdf.ln(50)
pdf.set_font('Handwriting' if pdf.has_custom_font else 'Arial', 'B' if not pdf.has_custom_font else '', 32)
pdf.set_text_color(0, 51, 102)
pdf.cell(0, 15, "INDIAN LEGAL SYSTEM", 0, 1, 'C')
pdf.set_font('Handwriting' if pdf.has_custom_font else 'Arial', '', 20)
pdf.cell(0, 12, "Ultimate Revise Mode", 0, 1, 'C')
pdf.set_font('Handwriting' if pdf.has_custom_font else 'Arial', '', 14)
pdf.set_text_color(100, 100, 100)
pdf.cell(0, 10, "Elegant. Concise. Handwritten.", 0, 1, 'C')

# --- CONTENT ---
pdf.add_page()
pdf.draw_notebook_lines()

pdf.section_header("1. DEFINITIONS & BASICS")
pdf.add_table(data_b1, col_widths=[50, 140])
pdf.add_highlight_box("MNEMONIC: 'Forensic Forums' | 'Juris Law' | MLI: Two Sides of Law-Medicine")

pdf.section_header("2. THREE PILLARS OF LAW")
pdf.add_table(data_b2, col_widths=[50, 140])
pdf.add_highlight_box("MNEMONIC: 'IPE' = I Prove Everything. IPC=Wrong, CrPC=How, IEA=Proof")

pdf.section_header("3. TYPES OF OFFENCES")
pdf.add_table(data_b3, col_widths=[50, 140])
pdf.add_highlight_box("MNEMONIC: 'CAN' = Cognizable Arrest No warrant\nTRAP: Cognizable=Police sends to Dr | Non-Cog=Magistrate", "TRAP")

pdf.section_header("4. COURTS & POWERS")
pdf.add_table(data_b4, col_widths=[40, 150])
pdf.add_highlight_box("MNEMONIC: 'SHSM' & '7-3-1' (CJM 7 | I-Class 3 | II-Class 1)")

pdf.section_header("5. INQUEST SYSTEMS")
pdf.add_table(data_b5, col_widths=[55, 135])
pdf.add_table(data_b5_mandatory, col_widths=[95, 95])
pdf.add_highlight_box("MNEMONIC: 'PPRDE' (Police, Prison, Rape, Dowry, Exhumation)\nTRAP: Coroner is NOT in India", "TRAP")

pdf.section_header("6. SUMMONS (SUBPOENA)")
pdf.add_table(data_b6, col_widths=[45, 145])
pdf.add_highlight_box("MNEMONIC: Criminal > Civil | Higher > Lower | First > Second")

pdf.section_header("7. EVIDENCE & DYING DECLARATION")
pdf.add_table(data_b7, col_widths=[45, 145])
pdf.add_highlight_box("MNEMONIC: 'MVP' (Magistrate > Dr > Police) | 'DOC' (Doc, Oral, Circ)")

pdf.section_header("8. WITNESSES")
pdf.add_table(data_b8, col_widths=[45, 145])
pdf.add_highlight_box("MNEMONIC: 'CEH' (Common, Expert, Hostile) | 193=7yrs for Lying")

pdf.section_header("9. STAGES IN COURT")
pdf.add_table(data_b9, col_widths=[45, 145])
pdf.add_highlight_box("MNEMONIC: 'OECR' (Oath, Exam-in-Chief, Cross, Re-exam)\nTRAP: Leading Qs allowed in CROSS only", "TRAP")

pdf.section_header("10. PUNISHMENTS (S.53 IPC)")
pdf.add_table(data_b10, col_widths=[95, 95])
pdf.add_highlight_box("MNEMONIC: 'DILFF' (Death, Imp Life, Imp, Forfeit, Fine)")

pdf.section_header("11. ALL NUMBERS - RAPID RECALL")
pdf.add_table(data_numbers, col_widths=[95, 95])

pdf.section_header("12. MNEMONIC MASTER LIST")
pdf.add_highlight_box(mnemonics_list)

pdf.section_header("13. TRAP ALERTS")
pdf.add_highlight_box(traps_list, "TRAP")

pdf.section_header("14. KEY COMPARISONS")
pdf.add_table(data_compare, col_widths=[50, 140])

pdf.section_header("15. RAPID FIRE - TEST YOURSELF")
pdf.add_table(data_rapid, col_widths=[95, 95], bold_headers=True)

# Save
output_filename = "Indian_Legal_System_Fixed.pdf"
try:
    pdf.output(output_filename)
    print(f"PDF Generated Successfully: {output_filename}")
except Exception as e:
    print(f"Error during save: {e}")