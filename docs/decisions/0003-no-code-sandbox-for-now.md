# 0003: No code sandbox for now

**Decision:** Tools are API calls with limited credentials and a timeout. We do not run model written code.

**Why:** A code sandbox adds a lot of complexity and we have no tool that needs it.

**What it means:** If we add a code or shell tool later, we add a sandbox in the same feature.

**Updated by 0008 (2026-12-30):** SQL written by the model is the one exception. It runs inside SQL Server under a read only login, after our own check.
