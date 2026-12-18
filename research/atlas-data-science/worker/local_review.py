"""Local two-pass review and generation. All candidate text comes from the model."""
import copy
import os
from engine import request


def transport(url, key=None, payload=None):
    if url != "http://127.0.0.1:17991/v1/chat/completions" or key is not None:
        raise ValueError("Expected the local inference endpoint")
    review = copy.deepcopy(payload)
    review["messages"][0]["content"] = ("You are the independent test reviewer. Inspect the given contract, "
        "previous code if present, and tests. Trace each case and identify the specific bugs. "
        "Return a concise implementation plan for a new implementation. Do not copy previous code.")
    review["messages"][1]["content"] += "\nYour role is review only. End with a checklist for the implementer."
    review.update(max_tokens=512, temperature=0.45)
    notes = request(url, None, review)["choices"][0]["message"]["content"]
    print("Local reviewer completed", flush=True)
    generation = copy.deepcopy(payload)
    prompt = generation["messages"][1]["content"]
    spec = prompt.split("\nPrevious result:", 1)[0]
    tests = prompt.partition("Your module must satisfy these fixed tests:\n")[2]
    generation["messages"][1]["content"] = (spec + "\nActual failing test cases from the previous isolated execution:\n" +
        prompt.partition("Failed or errored checks: ")[2].partition("\nPrevious source:")[0] +
        "\nFixed acceptance tests:\n" + tests +
        "\nIndependent model review:\n" + notes[:2500] +
        "\nWrite a fresh complete module for all test inputs. Imports are unnecessary for these contracts. Do not include an example, a test runner or any test code. Return only Python source.")
    generation.update(temperature=0.45, seed=int(os.environ.get("GITHUB_RUN_ID", "1")) % 2147483647)
    return request(url, None, generation)
