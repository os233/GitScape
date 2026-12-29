"""Ordered skill taxonomy shared by the wall and standalone gallery."""
# These curated groups are also checked against the actual SVG inventory.
GROUPS = {
    "编程语言 · Languages": ("python", "cpp", "java", "kotlin", "go", "rust"),
    "Web 与界面 · Frontend": ("javascript", "typescript", "html", "css", "react", "vue"),
    "工程工具与移动端 · Tools": ("git", "githubactions", "docker", "shell", "markdown", "android"),
}
def grouped(keys):
    group_by_key = {key: group for group, names in GROUPS.items() for key in names}
    groups = {}
    for key in keys:
        # Future bundled assets remain displayable even before classification.
        title = group_by_key.get(key, "其他 · Other")
        groups.setdefault(title, []).append(key)
    return groups.items()
