from __future__ import annotations

from src.models.resume import ResumeSchema


def build_resume_context(resume: dict, entry_project: str | None = None) -> str:
    """Build a focused resume context string for prompt injection."""
    schema = ResumeSchema.model_validate(resume)
    lines: list[str] = []
    lines.append(f"姓名：{schema.name}")
    lines.append(f"目标岗位：{schema.target_role}")
    lines.append(f"工作年限：{schema.years_of_experience} 年")
    lines.append(f"学历：{schema.education}")
    lines.append(f"技术栈：{', '.join(s.name + '(' + s.proficiency + ')' for s in schema.skills)}")
    lines.append("")

    for exp in schema.work_experience:
        lines.append(f"### {exp.company} | {exp.title} | {exp.duration}")
        for proj in exp.projects:
            marker = " **[切入项目]**" if proj.name == entry_project else ""
            lines.append(f"\n#### {proj.name}{marker}")
            lines.append(f"- 角色：{proj.role}")
            lines.append(f"- 周期：{proj.duration}")
            lines.append(f"- 技术栈：{', '.join(proj.tech_stack)}")
            lines.append(f"- 描述：{proj.description}")
            if proj.highlights:
                lines.append("- 亮点：")
                for h in proj.highlights:
                    lines.append(f"  - {h}")
            if proj.challenges:
                lines.append("- 挑战：")
                for c in proj.challenges:
                    lines.append(f"  - {c}")

    return "\n".join(lines)


def build_jd_context(jd_text: str) -> str:
    """Format raw JD text into a prompt section."""
    return f"## 目标职位 JD\n\n{jd_text}"
