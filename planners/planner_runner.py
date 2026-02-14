import json
import os

from schemas.taxi_semantic_schema import TAXI_SEMANTIC_SCHEMA
from prompts.planner_prompt import build_planner_prompt


api_key = os.environ.get("azure_api_key")
azure_endpoint = os.environ.get("azure_endpoint")


def _build_client():
    from openai import AzureOpenAI

    return AzureOpenAI(
        api_key=api_key,
        api_version="2024-12-01-preview",
        azure_endpoint=azure_endpoint,
    )


def run_planner(user_question: str) -> dict:
    messages = build_planner_prompt(schema=TAXI_SEMANTIC_SCHEMA, user_question=user_question)

    if not api_key or not azure_endpoint:
        return {
            "error": "MISSING_AZURE_CONFIG",
            "error_type": "CONFIG",
            "message": "Set azure_api_key and azure_endpoint environment variables.",
            "question": user_question,
        }

    client = _build_client()

    try:
        response = client.chat.completions.create(
            model="gpt-4.1-mini", messages=messages, temperature=0.0, max_tokens=300
        )

        content = response.choices[0].message.content
        return json.loads(content)

    except Exception as e:
        error_name = e.__class__.__name__
        if error_name == "BadRequestError":
            return {
                "error": "CONTENT_FILTERED",
                "error_type": "AZURE_POLICY",
                "message": str(e),
                "question": user_question,
            }
        if isinstance(e, json.JSONDecodeError):
            return {
                "error": "INVALID_JSON",
                "error_type": "PARSER",
                "raw_output": content,
                "question": user_question,
            }
        return {
            "error": "PLANNER_RUNTIME_ERROR",
            "error_type": error_name,
            "message": str(e),
            "question": user_question,
        }


if __name__ == "__main__":
    question = "Why did average fare increase by vendor last month?"

    plan = run_planner(question)

    print("PLANNER OUTPUT:")
    print(json.dumps(plan, indent=2))
