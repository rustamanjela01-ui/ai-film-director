# Contributing

Before submitting a change, describe the production problem it addresses. Reproducible, small examples are preferred to broad or untested claims.

1. Use original or redistributable test materials; remove secrets, client material and personal information.
2. Include the relevant sample shot plan or a minimal synthetic reproduction.
3. Run `python -m unittest discover -s tests -v`.
4. For editor changes, optionally run `node tests/ui_logic.test.cjs` (Node 18+; set PYTHON to the Python executable if needed) and test the actual browser UI.
5. Add a test for changed validation rules and explain any intentional breaking change.
6. Describe what was tested and what still requires visual or editorial review.

By contributing, you agree that your contributions may be distributed under the repository's [MIT License](LICENSE). Do not submit third-party code or assets for which you lack redistribution rights.
