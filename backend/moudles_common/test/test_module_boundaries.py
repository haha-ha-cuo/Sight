"""验证业务模块的公共接口边界，防止重构后再次穿透内部实现。"""

import ast
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULES = {
    "module_" + name
    for name in (
        "user",
        "agent",
        "source",
        "conversation",
        "task",
        "article",
        "reading",
        "message",
        "digest",
        "digest_item",
    )
} | {"moudles_common"}


class ModuleBoundaryTests(unittest.TestCase):
    def test_cross_module_imports_use_public_roots(self):
        for module in MODULES:
            for path in (ROOT / module).rglob("*.py"):
                if "test" in path.parts:
                    continue
                for node in ast.walk(ast.parse(path.read_text())):
                    imports = []
                    if isinstance(node, ast.ImportFrom) and node.level == 0:
                        imports = [node.module or ""]
                    elif isinstance(node, ast.Import):
                        imports = [alias.name for alias in node.names]
                    for imported in imports:
                        owner = imported.split(".")[0]
                        with self.subTest(file=path.relative_to(ROOT), imported=imported):
                            if owner in MODULES and owner != module:
                                self.assertEqual(imported, owner)
                            if module == "moudles_common":
                                self.assertNotIn(owner, MODULES - {"moudles_common"})

    def test_every_module_can_be_imported_first_in_fresh_process(self):
        for module in sorted(MODULES):
            with self.subTest(module=module):
                result = subprocess.run(
                    [sys.executable, "-c", f"import {module}"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
