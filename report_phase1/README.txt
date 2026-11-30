IIT GUWAHATI - B.Sc. (Honours) Data Science and Artificial Intelligence
CAPSTONE REPORT TEMPLATE | DA487 / DA488 / DA489

CONTENTS
main.tex             Report text, instructions, tables and checklist.
student_details.tex  Student details, course and project-stage settings.
neurips_2026.sty      Original supplied style; do not edit.
references.bib       Example references; replace with verified sources.
previous_report_entry.txt  BibTeX entry example for a preceding report.
README.txt           This guide.

FOR THE COORDINATOR: UPLOAD AND SHARE
1. Download IITG_BSc_Capstone_Overleaf_Template.zip. Keep it zipped.
2. Sign in to Overleaf and choose New Project > Upload Project.
3. Upload the ZIP and name the project IITG BSc Capstone Report Template.
4. Set the main document to main.tex and the compiler to pdfLaTeX if needed.
   Overleaf normally runs BibTeX automatically; recompile if references need it.
5. Keep showguidetrue and withmentorfalse in the master template.
6. Recompile and review. This template retains the supplied M.Tech limit of
   10 pages through Conclusion, excluding acknowledgements, declarations,
   references and appendices, with guidance hidden.
7. Choose Share, turn on link sharing and copy the VIEW / READ-ONLY link.
8. Send that link to students, asking each to make a separate copy.
   Share the ZIP as a fallback for students to upload to their own account.

FOR STUDENTS: MAKE YOUR OWN EDITABLE COPY
1. Sign in to Overleaf and open the coordinator's view-only link.
2. Use File > Make a copy, then name and create your own project copy.
3. Alternatively, download the ZIP and use New Project > Upload Project.
4. Rename your copy using your roll number and course code.
5. Edit student_details.tex, then write your report in main.tex.

COURSES AND TRIMESTERS
DA487: Capstone Project - Phase I; offered in Year 4, Trimester 10.
DA488: Capstone Project - Phase II; offered in Year 4, Trimester 11.
DA489: Capstone Project - Phase III; offered in Year 4, Trimester 12.
Enter the actual registration trimester/session. Eligible courses may be
registered together under the programme guidelines; each needs a separate
report, presentation video and evaluation.

SETTINGS EXAMPLES (edit numerical values in student_details.tex)
Arrangement                               CourseNumber ProjectStages ProjectStage
Standalone project for DA487                    1            1            1
Standalone project for DA488                    2            1            1
Standalone project for DA489                    3            1            1
Same project across DA487 + DA488, first report 1            2            1
Same project across DA487 + DA488, next report  2            2            2
Same project across all three, first report    1            3            1
Same project across all three, second report   2            3            2
Same project across all three, third report    3            3            3
For a project spanning DA488 + DA489, use CourseNumber 2 then 3 and
ProjectStage 1 then 2, with ProjectStages 2 in both reports.

TWO DIFFERENT PROJECTS
Use the continuing-project settings for the project covering two courses,
and standalone settings for the different project covering one course.
Use the same main title only within a continuing project.

REPORT CONTENT
Retain the nine main sections. Adapt examples to your actual project.
For projects spanning two courses, assign a distinct major objective to each
course. For three courses, assign three major objectives, one per course.
Later reports describe work completed up to that stage, cite preceding
reports, and explain progress beyond them. Do not present earlier work as new.
Keep a Conclusion and References in every report. Retain Future Work: give a
dated next-phase plan only when a further stage of this project is planned.
For standalone/final-stage reports, describe possible future extensions.
Mentor/supervisor is optional. The default template does not display a mentor.
If you have one, use withmentortrue and complete the mentor details.

FIGURES AND REFERENCES
Upload your own figures and use includegraphics where shown in main.tex.
The supplied blank pipeline frame is only a placeholder: replace it.
Every sample dataset/result/table value is illustrative, not a result to submit.
Use verified BibTeX entries and cite them with citep/citet as appropriate.
For a previous report, copy the entry in previous_report_entry.txt into
references.bib, complete its details and cite it in the earlier-work paragraph.

BEFORE SUBMISSION
Replace all placeholders, examples, sample numbers and TODOs.
Fill the AI-use declaration and code/data availability statement.
Include and check the course-specific presentation video link.
Complete the report checklist with [Yes], [No] or [NA] and explanations.
Set showguidefalse, recompile and check the final PDF and bibliography.
Do not alter style, margins, fonts or spacing to meet the page limit.
Check that Conclusion ends within page 10 with guidance hidden.
Download PDF and rename it <RollNo>_<CourseCode>_Capstone_Report.pdf.
Submit through the channel announced by the programme; an Overleaf link
does not replace the required report submission.

LOCAL COMPILATION (optional)
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex

The separate PDF preview shows the default standalone DA487 configuration
with guidance visible. It is a template preview, not a completed report.
