"""Build the reference directly from registered tools, without any API requests."""

import asyncio
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

RECIPES = {
    "search_skills": "recipes.md#find-specialized-python-skills",
    "normalize_title_and_get_skills": "recipes.md#understand-a-role",
    "get_career_skill_gap": "recipes.md#compare-two-occupations",
    "get_occupation_benchmark": "recipes.md#benchmark-a-lot-occupation",
    "get_posting_statistics": "recipes.md#investigate-demand-in-a-city",
    "query_core_lmi": "core-lmi.md#compare-employment-and-annual-earnings",
}


def describe_input(prop: dict) -> str:
    if "anyOf" in prop:
        return " or ".join(describe_input(option) for option in prop["anyOf"])
    if "enum" in prop:
        return ", ".join(f"`{json.dumps(value)}`" for value in prop["enum"])
    if "$ref" in prop:
        return str(prop["$ref"]).split("/")[-1]
    kind = str(prop.get("type", "object"))
    if kind == "string" and prop.get("pattern") == r"\S":
        return "nonblank string"
    if kind == "array":
        kind = f"array of {describe_input(prop['items'])}"
    for low, high in (
        ("minimum", "maximum"),
        ("minItems", "maxItems"),
        ("minLength", "maxLength"),
    ):
        if low in prop and high in prop:
            return f"{kind} ({prop[low]}–{prop[high]})"
        if low in prop:
            return f"{kind} (≥ {prop[low]})"
        if high in prop:
            return f"{kind} (≤ {prop[high]})"
    return kind


def generate_reference() -> None:
    from mcp_lightcast.server import mcp

    tools = asyncio.run(mcp.list_tools())
    lines = [
        "# MCP tool reference",
        "",
        f"**{len(tools)} tools, generated from the running server’s schemas.** This page rebuilds with every documentation deployment.",
        "",
        "Every tool except `get_analysis_skill` queries external Lightcast services. All are read-only, but may consume your subscription quota. Premium API permissions are independent of basic taxonomy access.",
        "",
    ]
    groups = {}
    for tool in tools:
        name = tool.name
        category = sorted(tool.tags)[0] if tool.tags else "other"
        groups.setdefault(category, []).append((name, tool))
    for group, entries in sorted(groups.items()):
        label = "Core LMI" if group == "core_lmi" else group.title()
        lines += [f"## {label}", ""]
        for name, tool in sorted(entries):
            schema = tool.parameters
            lines += [
                f"### `{name}`",
                "",
                tool.description or "",
                "",
            ]
            if name in RECIPES:
                lines += [f"[See an example](../{RECIPES[name]})", ""]
            lines += [
                "| Parameter | Type and limits | Default |",
                "| --- | --- | --- |",
            ]
            for key, prop in schema.get("properties", {}).items():
                default = (
                    "Required" if key in schema.get("required", []) else "Optional"
                )
                if "default" in prop:
                    default = f"`{json.dumps(prop['default'], ensure_ascii=False)}`"
                lines.append(f"| `{key}` | {describe_input(prop)} | {default} |")
            if not schema.get("properties"):
                lines.append("| No parameters | — | — |")
            for kind, spec in (("input", schema), ("output", tool.output_schema)):
                if not spec or (kind == "output" and not spec.get("properties")):
                    continue
                lines += ["", f'??? info "Full {kind} schema"', "", "    ```json"]
                lines += [
                    "    " + line for line in json.dumps(spec, indent=2).splitlines()
                ]
                lines += ["    ```", ""]
    dest = Path(__file__).resolve().parent.parent / "docs" / "reference" / "tools.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(lines) + "\n"
    if not dest.exists() or dest.read_text() != content:
        dest.write_text(content)


def bundle_site() -> None:
    """Copy the built site into the package, which serves it at /docs/."""
    from mcp_lightcast.docs_site import DOCS_URL

    root = Path(__file__).resolve().parent.parent
    bundle = root / "src" / "mcp_lightcast" / "_docs"
    shutil.rmtree(bundle, ignore_errors=True)
    # These two only work at the hosted address.
    shutil.copytree(
        root / "site", bundle, ignore=shutil.ignore_patterns("404.html", "sitemap.xml")
    )
    # Release notes link to hosted pages because GitHub releases reuse them. Keep
    # readers of the bundled copy on this server.
    for page in bundle.rglob("index.html"):
        up = "../" * len(page.parent.relative_to(bundle).parts)
        html = page.read_text(encoding="utf-8")
        page.write_text(
            re.sub(rf'<a href="{re.escape(DOCS_URL)}(?=[^"])', f'<a href="{up}', html),
            encoding="utf-8",
        )


if __name__ == "__main__":
    generate_reference()
    args = sys.argv[1:] or ["serve"]
    try:
        code = subprocess.call(
            ["zensical", *args], cwd=Path(__file__).resolve().parent.parent
        )
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    if code == 0 and args[0] == "build":
        bundle_site()
    raise SystemExit(code)
