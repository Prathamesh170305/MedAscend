from fpdf import FPDF
import os

# ==========================================
# 1. CONFIGURATION
# ==========================================
FONT_PATH = "PatrickHand-Regular.ttf"

class ElegantMCQ(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font('Arial', 'I', 8)
            self.set_text_color(150, 150, 150)
            self.cell(0, 10, 'Indian Legal System - MCQ Mode', 0, 0, 'R')
            self.ln(8)

    def footer(self):
        self.set_y(-12)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    def draw_notebook_lines(self):
        self.set_draw_color(225, 235, 250) # Pale Blue
        self.set_line_width(0.1)
        for y in range(20, 290, 8): 
            self.line(5, y, 205, y)

    def check_space(self, height_needed):
        if self.get_y() + height_needed > 280:
            self.add_page()
            self.draw_notebook_lines()

    def add_section_header(self, title):
        self.check_space(20)
        self.ln(5)
        font = 'Handwriting' if self.has_custom_font else 'Arial'
        self.set_font(font, 'B' if not self.has_custom_font else '', 20)
        self.set_text_color(0, 51, 102) # Navy
        self.cell(0, 10, title, 0, 1, 'C')
        self.ln(5)

    def add_question(self, q_num, q_data):
        # Calculate height
        # Rough estimate: Stem + 4 options + spacing
        height = 40 
        self.check_space(height)

        font = 'Handwriting' if self.has_custom_font else 'Arial'
        
        # Difficulty Color
        diff_color = {
            "Easy": (0, 128, 0),    # Green
            "Medium": (204, 204, 0),# Dark Yellow/Gold
            "Hard": (204, 0, 0)     # Red
        }
        dc = diff_color.get(q_data['diff'], (0,0,0))

        # Question Stem
        self.set_font(font, '', 12)
        self.set_text_color(0, 0, 0)
        
        # Draw Metadata (Diff | Concept)
        self.set_font_size(10)
        self.set_text_color(*dc)
        self.write(5, f"[{q_data['diff']}] ")
        self.set_text_color(100, 100, 100)
        self.write(5, f"Concept: {q_data['concept']}")
        self.ln(6)

        # Question Text
        self.set_font_size(13)
        self.set_text_color(0, 0, 0)
        self.multi_cell(0, 6, self.safe_str(f"Q{q_num}. {q_data['stem']}"))
        self.ln(2)

        # Options
        self.set_font_size(12)
        options = ['A', 'B', 'C', 'D']
        for i, opt in enumerate(options):
            self.cell(10, 6, f"{opt})", 0, 0)
            self.multi_cell(0, 6, self.safe_str(q_data[f'opt_{opt}']))
        
        self.ln(4)
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y()) # Separator line
        self.ln(4)

    def add_explanation(self, q_num, q_data):
        self.check_space(50)
        
        font = 'Handwriting' if self.has_custom_font else 'Arial'
        
        # Header Box
        self.set_font(font, '', 12)
        self.set_fill_color(240, 248, 255) # Alice Blue
        self.set_text_color(0, 0, 0)
        self.cell(0, 8, f"  Explanation for Q{q_num}", 1, 1, 'L', fill=True)
        
        # Correct Answer
        self.set_text_color(0, 100, 0) # Green
        self.multi_cell(0, 6, self.safe_str(f"CORRECT: {q_data['correct']} - {q_data[f'opt_{q_data['correct']}']}"))
        
        # Why Correct
        self.set_text_color(0, 0, 0)
        self.write(6, "Why: ")
        self.multi_cell(0, 6, self.safe_str(q_data['why_correct']))
        
        # Memory Aid (if exists)
        if q_data.get('memo'):
            self.set_fill_color(255, 255, 204) # Yellow
            self.multi_cell(0, 6, self.safe_str(f"MEMO: {q_data['memo']}"), border=1, fill=True)
        
        self.ln(4)

    def add_answer_key(self, questions):
        self.check_space(40)
        self.add_section_header("ANSWER KEY")
        
        font = 'Handwriting' if self.has_custom_font else 'Arial'
        self.set_font(font, '', 12)
        self.set_text_color(0, 0, 0)
        
        # Grid layout (5 cols)
        col_width = 35
        for i in range(0, len(questions), 5):
            # Row of Question Numbers
            self.set_fill_color(230, 230, 230)
            for j in range(5):
                if i+j < len(questions):
                    self.cell(col_width, 6, f"Q{i+j+1}", 1, 0, 'C', fill=True)
            self.ln()
            # Row of Answers
            self.set_fill_color(255, 255, 255)
            for j in range(5):
                if i+j < len(questions):
                    self.cell(col_width, 6, questions[i+j]['correct'], 1, 0, 'C', fill=True)
            self.ln()
        self.ln(5)

    def safe_str(self, text):
        replacements = {
            '\u2018': "'", '\u2019': "'", '\u201c': '"', '\u201d': '"',
            '\u2013': '-', '\u2014': '-', '\u2022': '-', '→': '->'
        }
        for char, repl in replacements.items():
            text = text.replace(char, repl)
        if not self.has_custom_font:
             return text.encode('latin-1', 'replace').decode('latin-1')
        return text

# ==========================================
# 2. MCQ CONTENT (Generated from your notes)
# ==========================================

questions = [
    {
        "stem": "In which of the following cases is a Magistrate's Inquest MANDATORY?",
        "opt_A": "Suicide by hanging",
        "opt_B": "Accidental drowning",
        "opt_C": "Death in Police Custody",
        "opt_D": "Road Traffic Accident",
        "correct": "C",
        "diff": "Medium",
        "concept": "Inquest Types (PPRDE)",
        "why_correct": "Under S.176 CrPC, Magistrate's Inquest is mandatory for 'PPRDE': Police custody death, Prison death, Rape in custody, Dowry death, Exhumation.",
        "memo": "PPRDE = Police, Prison, Rape, Dowry, Exhumation"
    },
    {
        "stem": "Which section of the IPC deals with the punishment for Perjury (giving false evidence)?",
        "opt_A": "Section 191 IPC",
        "opt_B": "Section 193 IPC",
        "opt_C": "Section 174 IPC",
        "opt_D": "Section 304 IPC",
        "correct": "B",
        "diff": "Easy",
        "concept": "Important Sections",
        "why_correct": "S.191 DEFINES Perjury, but S.193 prescribes the PUNISHMENT (up to 7 years imprisonment).",
        "memo": "193 = 7 years for lying"
    },
    {
        "stem": "Leading questions are legally permitted during which stage of evidence recording?",
        "opt_A": "Examination-in-Chief",
        "opt_B": "Cross-Examination",
        "opt_C": "Re-Examination",
        "opt_D": "Court Questions",
        "correct": "B",
        "diff": "Medium",
        "concept": "Court Procedures",
        "why_correct": "Leading questions (suggesting the answer) are strictly allowed ONLY in Cross-Examination to test the witness. They are forbidden in Chief and Re-exam.",
        "memo": "TRAP: Only CROSS allows LEADING questions."
    },
    {
        "stem": "A doctor is summoned by a Criminal Court and a Civil Court on the same day. Which rule applies?",
        "opt_A": "Attend Civil Court as it pays conduct money immediately",
        "opt_B": "Attend Criminal Court as it has higher priority",
        "opt_C": "Attend whichever summons was received first",
        "opt_D": "Attend the Court closest to the hospital",
        "correct": "B",
        "diff": "Medium",
        "concept": "Summons Priority",
        "why_correct": "Priority Rule 1: Criminal Court > Civil Court. The nature of the case (state interest/liberty) takes precedence over civil disputes.",
        "memo": "Criminal > Civil | Higher > Lower | First > Second"
    },
    {
        "stem": "Which of the following is NOT true regarding a Dying Declaration?",
        "opt_A": "It can be recorded by a doctor if Magistrate is unavailable",
        "opt_B": "The declarant must be under expectation of death (in India)",
        "opt_C": "No oath is administered",
        "opt_D": "It is admissible in both civil and criminal cases",
        "correct": "B",
        "diff": "Hard",
        "concept": "Dying Declaration Rules",
        "why_correct": "In India, expectation of death is NOT required for validity (unlike UK law). As long as the person dies later, the statement is valid.",
        "memo": "TRAP: Expectation of death NOT needed in India."
    },
    {
        "stem": "The punishment power of a Chief Judicial Magistrate (CJM) extends to imprisonment up to:",
        "opt_A": "3 years",
        "opt_B": "7 years",
        "opt_C": "10 years",
        "opt_D": "Life imprisonment",
        "correct": "B",
        "diff": "Easy",
        "concept": "Powers of Courts",
        "why_correct": "CJM can award up to 7 years imprisonment. Assistant Sessions Judge = 10 years. Magistrate I Class = 3 years.",
        "memo": "7-3-1 rule (CJM=7, I Class=3, II Class=1)"
    },
    {
        "stem": "Medical evidence given by a doctor in court is considered:",
        "opt_A": "Substantive evidence",
        "opt_B": "Corroborative evidence",
        "opt_C": "Hearsay evidence",
        "opt_D": "Conclusive proof",
        "correct": "B",
        "diff": "Medium",
        "concept": "Value of Evidence",
        "why_correct": "Medical evidence is an opinion (Expert Witness). It supports (corroborates) the facts but cannot stand alone as substantive proof of guilt.",
        "memo": "TRAP: Medical evidence is CORROBORATIVE, not Proof."
    },
    {
        "stem": "Which of the following is a Cognizable offence?",
        "opt_A": "Minor assault",
        "opt_B": "Public nuisance",
        "opt_C": "Rape",
        "opt_D": "Cheating",
        "correct": "C",
        "diff": "Easy",
        "concept": "Offence Types",
        "why_correct": "Cognizable offences are serious crimes (Rape, Murder, Dowry Death) where police can arrest WITHOUT a warrant.",
        "memo": "CAN = Cognizable Arrest No warrant"
    },
    {
        "stem": "Conduct money in a Civil case must be paid:",
        "opt_A": "After the evidence is recorded",
        "opt_B": "At the time of serving the summons",
        "opt_C": "By the State government later",
        "opt_D": "Only if the witness asks for it",
        "correct": "B",
        "diff": "Medium",
        "concept": "Conduct Money",
        "why_correct": "In Civil cases, conduct money (fee for expenses) must be paid at the time of summons. In Criminal cases, the State pays later.",
        "memo": "Civil = Cash Now | Criminal = State Later"
    },
    {
        "stem": "Match the following Inquest sections with the correct authority:",
        "opt_A": "S.174 CrPC - Magistrate; S.176 CrPC - Police",
        "opt_B": "S.174 CrPC - Police; S.176 CrPC - Magistrate",
        "opt_C": "S.174 IPC - Police; S.176 IPC - Magistrate",
        "opt_D": "S.174 IEA - Magistrate; S.176 IEA - Police",
        "correct": "B",
        "diff": "Easy",
        "concept": "Inquest Sections",
        "why_correct": "S.174 CrPC is Police Inquest. S.176 CrPC is Magistrate Inquest. Note the Act is CrPC, not IPC.",
        "memo": "174=Police, 176=Magistrate"
    },
    {
        "stem": "A 'Hostile Witness' is defined under which section?",
        "opt_A": "S.191 IPC",
        "opt_B": "S.154 IEA",
        "opt_C": "S.45 IEA",
        "opt_D": "S.174 CrPC",
        "correct": "B",
        "diff": "Hard",
        "concept": "Witness Types",
        "why_correct": "While S.191 IPC defines False Evidence, the procedure to declare a witness Hostile (permitting cross-exam by own lawyer) is S.154 Indian Evidence Act.",
        "memo": "Hostile = S.154 IEA"
    },
    {
        "stem": "Assertion (A): A doctor can be both a common witness and an expert witness in the same case.\nReason (R): He describes observed facts (injuries) and gives opinion (cause of death).",
        "opt_A": "Both A and R are true, and R is correct explanation of A",
        "opt_B": "Both A and R are true, but R is NOT explanation of A",
        "opt_C": "A is true but R is false",
        "opt_D": "A is false but R is true",
        "correct": "A",
        "diff": "Medium",
        "concept": "Dual Role of Doctor",
        "why_correct": "A doctor acts as a Common Witness when stating facts (size of wound) and an Expert Witness when interpreting them (nature of weapon).",
        "memo": "Common = SAW | Expert = THINK"
    }
]

# ==========================================
# 3. GENERATION LOGIC
# ==========================================

pdf = ElegantMCQ()
pdf.set_auto_page_break(auto=False)
pdf.set_margins(10, 10, 10)

# Load Font
if os.path.exists(FONT_PATH):
    pdf.add_font('Handwriting', '', FONT_PATH, uni=True)
    pdf.add_font('Handwriting', 'B', FONT_PATH, uni=True)
    pdf.has_custom_font = True
    print("Font loaded.")
else:
    print("WARNING: Font not found. Using Arial.")
    pdf.has_custom_font = False

# --- COVER ---
pdf.add_page()
pdf.draw_notebook_lines()
pdf.ln(60)
pdf.set_font('Handwriting' if pdf.has_custom_font else 'Arial', 'B', 32)
pdf.set_text_color(0, 51, 102)
pdf.cell(0, 15, "INDIAN LEGAL SYSTEM", 0, 1, 'C')
pdf.set_font('Handwriting' if pdf.has_custom_font else 'Arial', '', 24)
pdf.cell(0, 15, "MCQ MODE", 0, 1, 'C')
pdf.set_font_size(14)
pdf.set_text_color(100, 100, 100)
pdf.cell(0, 10, "Ultimate Production v5.0 | NEET-PG Style", 0, 1, 'C')

# --- QUESTIONS ---
pdf.add_page()
pdf.draw_notebook_lines()
pdf.add_section_header("QUESTIONS")

for i, q in enumerate(questions):
    pdf.add_question(i+1, q)

# --- ANSWER KEY ---
pdf.add_page()
pdf.draw_notebook_lines()
pdf.add_answer_key(questions)

# --- EXPLANATIONS ---
pdf.add_section_header("DETAILED EXPLANATIONS")
for i, q in enumerate(questions):
    pdf.add_explanation(i+1, q)

# Save
output_filename = "Indian_Legal_System_MCQ_Mode.pdf"
try:
    pdf.output(output_filename)
    print(f"MCQ PDF Generated: {output_filename}")
except Exception as e:
    print(f"Error: {e}")