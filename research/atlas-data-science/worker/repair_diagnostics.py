"""Replay the saved repair against individual independent assertions in Docker."""
import ast
import copy
import json
from pathlib import Path
import tempfile
from engine import qa, save


def cases(statement):
    if isinstance(statement, ast.For) and isinstance(statement.iter, (ast.List, ast.Tuple)):
        for value in statement.iter.elts:
            trial = copy.deepcopy(statement)
            trial.iter.elts = [value]
            yield trial
    else:
        yield statement


def annotate(root):
    path = root / "checkpoint.json"
    state = json.loads(path.read_text())
    for task, prior in state.get("repairs", {}).items():
        if task not in ("IAI-008", "IAI-017"):
            continue
        fixture = (root / "acceptance" / (task + ".py")).read_text()
        template = ast.parse(fixture)
        with tempfile.TemporaryDirectory() as folder:
            scratch = Path(folder)
            (scratch / "acceptance").mkdir()
            results = []
            for node in ast.walk(template):
                if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                    continue
                for statement in (case for line in node.body for case in cases(line)):
                    if not isinstance(statement, (ast.Expr, ast.With, ast.For)):
                        continue
                    tree = copy.deepcopy(template)
                    method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.lineno == node.lineno)
                    method.body = [statement]
                    (scratch / "acceptance" / (task + ".py")).write_text(ast.unparse(tree))
                    if not qa(prior["source"], task, scratch):
                        results.append(ast.unparse(statement))
            if results:
                prior["checks"] = ["Isolated failing assertion: " + r for r in results]
    save(path, state)
