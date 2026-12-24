"""The official one-colour logos of tools. logos.json holds the shapes: (colour, left, top, size, outline)."""
import json
import re
from pathlib import Path

from .colour import visible

SHAPES = json.loads((Path(__file__).parent / "logos.json").read_text(encoding="utf-8"))
ALIAS = {       # other names for the same logo, in small letters without spaces and signs
    "oraclecloudoci": "oracle", "oraclecloud": "oracle", "oci": "oracle", "aws": "amazonwebservices", "amazon": "amazonwebservices", "microsoftazure": "azure",
    "gcp": "googlecloud", "vertexai": "googlecloud", "sqlserver": "microsoftsqlserver", "postgres": "postgresql", "nvidiasionna": "nvidia",
    "cuda": "nvidia", "nextjs": "nextdotjs", "nodejs": "nodedotjs", "vuejs": "vuedotjs", "html": "html5", "c++": "cplusplus", "c#": "csharp",
    "bash": "gnubash", "jsp": "java", "transformers": "huggingface", "sentencetransformers": "huggingface", "jwt": "jsonwebtokens", "wandb": "weightsandbiases",
    "airflow": "apacheairflow", "kafka": "apachekafka", "spark": "apachespark", "hadoop": "apachehadoop", "maven": "apachemaven",
    "tailwind": "tailwindcss", "mcp": "modelcontextprotocol", "colab": "googlecolab", "gemini": "googlegemini", "mistral": "mistralai",
}
PLAIN = {"sql": "database", "restapi": "server", "rag": "search", "llm": "spark", "linuxcommandline": "terminal"}      # a pixel icon instead of a logo


def key(tool):
    """The name of the logo. A part of a product gets the logo of the product: "AWS Lambda" the one of AWS."""
    words = [re.sub(r"[^a-z0-9+#]", "", word) for word in tool.lower().split()]
    for end in range(len(words), 0, -1):
        name = "".join(words[:end])
        name = ALIAS.get(name, name)
        if name in SHAPES or name in PLAIN:
            return name
    return "".join(words)


def draw(tool, x, y, size, background):
    """The logo as an SVG path, `size` pixels wide and in a colour that stands out; "" when we have none."""
    if key(tool) not in SHAPES:
        return ""
    colour, left, top, box, outline = SHAPES[key(tool)]
    scale = size / box
    return (f'<path fill="{visible(colour, background, 3.6)}" transform="translate({x - left * scale:.2f} {y - top * scale:.2f})'
            f'scale({scale:.4f})" d="{outline}"/>')
