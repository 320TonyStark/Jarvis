import json
import tempfile
import unittest
import time
import threading
from pathlib import Path
from unittest.mock import patch

from orchestration.ai_worker import (ARTIFACT_PACKAGE_SCHEMA, DEFAULT_PROJECT_CONTEXT_FILES, OllamaBackend, generate_artifact_package, load_project_context, make_task_input, process_one, parse_artifact_package)
from orchestration.local_queue import LocalTaskQueue, QueueError


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1):
        raw = json.dumps(self.payload).encode("utf-8")
        return raw if size < 0 else raw[:size]


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.queue = LocalTaskQueue(Path(self.temp_dir.name) / "tasks.sqlite3")
    def tearDown(self): self.temp_dir.cleanup()

    def test_default_context_files_stay_within_worker_size_budgets(self):
        self.assertNotIn("README.md", DEFAULT_PROJECT_CONTEXT_FILES)
        loaded = load_project_context(list(DEFAULT_PROJECT_CONTEXT_FILES), project_root=Path(__file__).resolve().parents[1])
        self.assertEqual(
            [item["path"] for item in loaded],
            list(DEFAULT_PROJECT_CONTEXT_FILES),
        )

    def test_task_prompt_serializes_task_data(self):
        prompt = make_task_input({"id":"abc","title":"Review prototype","payload":{"team":"QA"}})
        self.assertIn('"team": "QA"', prompt)
        self.assertIn("Review prototype", prompt)

    def test_project_context_is_loaded_and_added_to_prompt(self):
        root = Path(self.temp_dir.name)
        (root / "orchestration").mkdir()
        (root / "orchestration" / "LOCAL_QUEUE.md").write_text(
            "Jarvis uses a local SQLite queue.", encoding="utf-8"
        )
        task = {
            "id": "context-test",
            "title": "Document Jarvis accurately",
            "payload": {"context_files": ["orchestration/LOCAL_QUEUE.md"]},
        }
        prompt = make_task_input(task, project_root=root)
        self.assertIn("Jarvis uses a local SQLite queue.", prompt)
        self.assertIn("project_context", prompt)
        self.assertNotIn("context_files", prompt)

    def test_default_project_context_is_loaded_without_task_configuration(self):
        root = Path(self.temp_dir.name)
        (root / "README.md").write_text("Jarvis project overview.", encoding="utf-8")
        with patch("orchestration.ai_worker.DEFAULT_PROJECT_CONTEXT_FILES", ("README.md",)):
            prompt = make_task_input({
                "id": "automatic-context",
                "title": "Explain the project",
                "payload": {"team_id": "direction"},
            }, project_root=root)
        self.assertIn("Jarvis project overview.", prompt)
        self.assertIn("project_context", prompt)

    def test_default_task_context_retrieves_relevant_shared_memory(self):
        root = Path(self.temp_dir.name)
        (root / "shared-memory").mkdir()
        (root / "shared-memory" / "DECISIONS.md").write_text(
            "# Decision Log\n\n## Queue cancellation\n"
            "Task cancellation and artifact publication are serialized with a SQLite write transaction.",
            encoding="utf-8",
        )
        with patch("orchestration.ai_worker.DEFAULT_PROJECT_CONTEXT_FILES", ()):
            prompt = make_task_input({
                "id": "memory-retrieval",
                "title": "Fix task cancellation during artifact publication",
                "payload": {"team_id": "engineering"},
            }, project_root=root)
        self.assertIn("shared_memory", prompt)
        self.assertIn("Queue cancellation", prompt)
        self.assertIn("shared-memory/DECISIONS.md", prompt)

    def test_process_one_uses_explicit_project_root_for_shared_memory(self):
        root = Path(self.temp_dir.name)
        (root / "shared-memory").mkdir()
        (root / "shared-memory" / "DECISIONS.md").write_text(
            "# Worker Root\n\n## Context loading\n"
            "The worker must load shared memory from its configured project root.",
            encoding="utf-8",
        )
        task_id = self.queue.enqueue(
            "Load memory from configured project root",
            {"team_id": "art", "include_shared_memory": True,
             "brief": "Use the configured project root for shared memory."},
        )

        class CapturingBackend:
            model = "fake-root"
            prompt = ""
            def generate(self, prompt):
                self.prompt = prompt
                return json.dumps({
                    "summary": "Created a root-aware acceptance artifact.",
                    "files": [{"path": "ROOT_TEST.md", "content": "# Root test\n\nThe configured project root was used."}],
                })

        backend = CapturingBackend()
        with patch("orchestration.ai_worker.DEFAULT_PROJECT_CONTEXT_FILES", ()):
            self.assertTrue(process_one(
                self.queue, backend, "worker-root",
                workspace=root / "artifacts", project_root=root,
            ))
        self.assertIn("shared_memory", backend.prompt)
        self.assertIn("shared-memory/DECISIONS.md", backend.prompt)
        self.assertEqual(self.queue.get_task(task_id)["status"], "completed")

    def test_explicit_context_override_disables_memory_unless_enabled(self):
        root = Path(self.temp_dir.name)
        (root / "shared-memory").mkdir()
        (root / "shared-memory" / "DECISIONS.md").write_text(
            "# Private context\n\nExplicit memory override test.",
            encoding="utf-8",
        )
        task = {
            "id": "memory-disabled",
            "title": "Private context retrieval",
            "payload": {"context_files": []},
        }
        self.assertNotIn("shared_memory", make_task_input(task, project_root=root))
        task["payload"]["include_shared_memory"] = True
        self.assertIn("shared_memory", make_task_input(task, project_root=root))

    def test_explicit_empty_context_list_disables_default_context(self):
        root = Path(self.temp_dir.name)
        (root / "README.md").write_text("Do not include this excerpt.", encoding="utf-8")
        with patch("orchestration.ai_worker.DEFAULT_PROJECT_CONTEXT_FILES", ("README.md",)):
            prompt = make_task_input({
                "id": "no-context",
                "title": "Minimal task",
                "payload": {"context_files": []},
            }, project_root=root)
        self.assertNotIn("Do not include this excerpt.", prompt)
        self.assertNotIn('"project_context"', prompt)

    def test_project_context_rejects_sensitive_and_outside_paths(self):
        root = Path(self.temp_dir.name)
        (root / ".env").write_text("API_KEY=not-for-model", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Sensitive"):
            load_project_context([".env"], project_root=root)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            load_project_context(["../outside.md"], project_root=root)

    def test_artifact_parser_rejects_placeholder_content(self):
        package = json.dumps({
            "summary": "Created a documentation file.",
            "files": [{"path": "README.md",
                       "content": "This is a placeholder for the complete documentation."}]
        })
        with self.assertRaisesRegex(ValueError, "placeholder"):
            parse_artifact_package(package)

    def test_exact_artifact_mode_rejects_unapproved_paths(self):
        package = json.dumps({
            "summary": "Updated one approved script.",
            "files": [
                {"path": "scripts/city_hud.gd", "content": "extends CanvasLayer\n"},
                {"path": "scenes/main.tscn", "content": "[gd_scene format=3]\n"},
            ],
        })
        with self.assertRaisesRegex(ValueError, "outside the exact approved set"):
            parse_artifact_package(
                package, ["scripts/city_hud.gd"], exact_paths=True
            )

    def test_retry_prompt_includes_feedback_without_full_roster(self):
        prompt = make_task_input({
            "id": "abc",
            "title": "Build contender",
            "payload": {
                "team_id": "art",
                "registered_team_identity_ids": [f"agent-{i}" for i in range(50)],
                "required_deliverables": ["CONCEPT.md", "index.html"],
            },
            "error": "Missing index.html",
        })
        self.assertIn("previous_attempt_error", prompt)
        self.assertIn("Missing index.html", prompt)
        self.assertIn("required_deliverables", prompt)
        self.assertNotIn("registered_team_identity_ids", prompt)
        self.assertNotIn("agent-49", prompt)

    def test_repair_feedback_is_passed_to_worker_as_specific_diagnostic(self):
        prompt = make_task_input({
            "id": "abc",
            "title": "Repair contender",
            "payload": {
                "team_id": "art",
                "required_deliverables": ["index.html"],
                "repair_feedback": "Validator failed: missing src/main.js",
            },
        })
        self.assertIn("previous_attempt_error", prompt)
        self.assertIn("missing src/main.js", prompt)
        self.assertIn("repair_instruction", prompt)
        self.assertIn("correct it", prompt)

    @patch("orchestration.ai_worker.urlopen")
    def test_ollama_backend_posts_chat_request(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({"message":{"content":"Concrete deliverable"}})
        backend = OllamaBackend(
            "http://localhost:11434/", "test-model", timeout=12,
            system_prompt="scoped implementation role",
        )
        self.assertEqual(backend.generate("hello"), "Concrete deliverable")
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:11434/api/chat")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], "test-model")
        self.assertEqual(body["messages"][0], {
            "role": "system", "content": "scoped implementation role"
        })
        self.assertFalse(body["stream"])
        self.assertEqual(body["format"], ARTIFACT_PACKAGE_SCHEMA)
        self.assertEqual(body["format"]["type"], "object")
        self.assertEqual(body["format"]["required"], ["summary", "files"])
        self.assertFalse(body["format"]["additionalProperties"])
        file_schema = body["format"]["properties"]["files"]
        self.assertEqual(file_schema["minItems"], 1)
        self.assertEqual(file_schema["maxItems"], 12)
        self.assertEqual(
            file_schema["items"]["required"], ["path", "content"]
        )
        self.assertFalse(file_schema["items"]["additionalProperties"])
        self.assertEqual(body["keep_alive"], "30m")

    @patch("orchestration.ai_worker.urlopen")
    def test_ollama_backend_rejects_truncated_generation(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({
            "message": {"content": '{"summary":"partial"}'},
            "done": True,
            "done_reason": "length",
        })
        backend = OllamaBackend("http://localhost:11434", "test-model")
        with self.assertRaisesRegex(RuntimeError, "generation was incomplete"):
            backend.generate("generate a complete artifact")

    def test_ollama_backend_rejects_invalid_output_budget(self):
        with patch.dict("os.environ", {"OLLAMA_NUM_PREDICT": "128"}):
            with self.assertRaisesRegex(ValueError, "between 256 and 32768"):
                OllamaBackend("http://localhost:11434", "test-model")

    def test_ollama_backend_rejects_oversized_responses(self):
        class OversizedResponse:
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, size=-1):
                return b"x" * size

        backend = OllamaBackend("http://127.0.0.1:11434", "test-model")
        with patch("orchestration.ai_worker.MAX_OLLAMA_RESPONSE_BYTES", 32), \
             patch("orchestration.ai_worker.urlopen", return_value=OversizedResponse()):
            with self.assertRaisesRegex(RuntimeError, "Ollama response exceeded 32 bytes"):
                backend.generate("test prompt")

    def test_process_one_persists_result(self):
        class FakeBackend:
            model = "fake-local"
            def generate(self, prompt):
                return json.dumps({
                    "summary": "Designed a testable prototype.",
                    "files": [{"path": "index.html", "content": "<h1>Prototype</h1>"}]
                })
        workspace = Path(self.temp_dir.name) / "contenders"
        self.queue.enqueue("Design prototype", {"team_id":"engineering"})
        self.assertTrue(process_one(
            self.queue, FakeBackend(), "worker-test", workspace=workspace
        ))
        task = self.queue.list_tasks()[0]
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["result"]["summary"], "Designed a testable prototype.")
        self.assertEqual(task["result"]["backend"], "FakeBackend")
        self.assertEqual(task["result"]["artifact_paths"], [
            "index.html", "PLAYTEST_REPORT.md", "PEER_REVIEW.md", "REVISION_LOG.md", "CONTENT_RATING.json"
        ])
        self.assertEqual(
            (workspace / "engineering" / "index.html").read_text(),
            "<h1>Prototype</h1>"
        )
        self.assertIn("NOT RUN", (workspace / "engineering" / "PLAYTEST_REPORT.md").read_text())
        self.assertIn("PENDING", (workspace / "engineering" / "PEER_REVIEW.md").read_text())


    def test_cancel_during_artifact_persistence_is_serialized_with_completion(self):
        task_id = self.queue.enqueue("Cancel during artifact publication", {"team_id": "art"})
        workspace = Path(self.temp_dir.name) / "contenders"
        cancel_attempted = threading.Event()
        cancel_finished = threading.Event()
        cancel_errors = []
        cancel_threads = []

        original_persist = __import__(
            "orchestration.ai_worker", fromlist=["persist_artifact_package"]
        ).persist_artifact_package

        def request_cancel():
            cancel_attempted.set()
            try:
                self.queue.cancel(task_id, "operator", "Cancel during persistence")
            except QueueError as exc:
                cancel_errors.append(str(exc))
            finally:
                cancel_finished.set()

        def persistence_with_concurrent_cancel(task, package, target):
            canceller = threading.Thread(target=request_cancel)
            cancel_threads.append(canceller)
            canceller.start()
            self.assertTrue(cancel_attempted.wait(timeout=2))
            return original_persist(task, package, target)

        class FakeBackend:
            model = "fake-local"
            def generate(self, prompt):
                return json.dumps({
                    "summary": "Published a package while cancellation competed for the queue lock.",
                    "files": [{"path": "index.html", "content": "<h1>Atomic publication</h1>"}],
                })

        with patch(
            "orchestration.ai_worker.persist_artifact_package",
            side_effect=persistence_with_concurrent_cancel,
        ):
            self.assertTrue(process_one(
                self.queue, FakeBackend(), "worker-atomic", workspace=workspace
            ))

        for canceller in cancel_threads:
            canceller.join(timeout=3)
            self.assertFalse(canceller.is_alive(), "cancellation should unblock after completion commits")
        task = self.queue.get_task(task_id)
        self.assertEqual(task["status"], "completed")
        self.assertTrue(cancel_finished.is_set())
        self.assertEqual(len(cancel_errors), 1)
        self.assertIn("Only queued or leased", cancel_errors[0])
        self.assertEqual(
            (workspace / "art" / "index.html").read_text(encoding="utf-8"),
            "<h1>Atomic publication</h1>",
        )
        self.assertEqual(
            [event["event_type"] for event in self.queue.list_events(task_id)],
            ["queued", "leased", "completed"],
        )

    def test_cancelled_task_does_not_persist_model_output(self):
        task_id = self.queue.enqueue("Cancel during inference", {"team_id": "art"})

        class CancellingBackend:
            model = "fake-local"
            def generate(self, prompt):
                self.queue.cancel(task_id, "operator", "Stop before artifact persistence")
                return json.dumps({
                    "summary": "Generated output that must be discarded.",
                    "files": [{"path": "index.html", "content": "<h1>Discard me</h1>"}],
                })

            def __init__(self, queue):
                self.queue = queue

        workspace = Path(self.temp_dir.name) / "contenders"
        self.assertTrue(process_one(
            self.queue, CancellingBackend(self.queue), "worker-cancel",
            workspace=workspace,
        ))
        task = self.queue.get_task(task_id)
        self.assertEqual(task["status"], "cancelled")
        self.assertFalse(workspace.exists())

    def test_runtime_policy_allows_only_bounded_artifact_work(self):
        from orchestration.ai_worker import validate_task_policy

        validate_task_policy({"payload": {
            "requested_operations": ["generate_artifacts", "review"],
            "worker_permissions": ["artifact_write"],
        }})

    def test_runtime_policy_rejects_protected_operations_even_if_task_claims_approval(self):
        from orchestration.ai_worker import TaskPolicyError, validate_task_policy

        with self.assertRaisesRegex(TaskPolicyError, "cannot perform"):
            validate_task_policy({"payload": {
                "requested_operations": ["deployment"],
                "approved_operations": ["deployment"],
            }})

    def test_runtime_policy_rejects_shell_and_network_permissions(self):
        from orchestration.ai_worker import TaskPolicyError, validate_task_policy

        for permission in ("shell", "network", "github_write", "secret_read"):
            with self.subTest(permission=permission):
                with self.assertRaises(TaskPolicyError):
                    validate_task_policy({"payload": {
                        "worker_permissions": [permission],
                    }})

    def test_policy_denial_fails_task_without_calling_model_or_writing_files(self):
        class NeverCalled:
            def generate(self, prompt):
                raise AssertionError("policy-denied task must not reach the model")

        task_id = self.queue.enqueue("Attempt a protected operation", {
            "team_id": "qa",
            "requested_operations": ["deployment"],
        })
        workspace = Path(self.temp_dir.name) / "contenders"
        self.assertTrue(process_one(
            self.queue, NeverCalled(), "worker-policy", workspace=workspace
        ))
        task = self.queue.get_task(task_id)
        self.assertEqual(task["status"], "failed")
        self.assertIn("Human approval", task["error"])
        self.assertFalse(workspace.exists())

    def test_worker_interruption_stops_heartbeat_and_expired_lease_recovers_after_restart(self):
        database = Path(self.queue.database)
        task_id = self.queue.enqueue("Recover after worker interruption", {"team_id": "qa"})

        class InterruptedBackend:
            model = "fake-interrupted"
            def generate(self, prompt):
                raise SystemExit("simulated worker process interruption")

        workspace = Path(self.temp_dir.name) / "contenders"
        with self.assertRaises(SystemExit):
            process_one(
                self.queue, InterruptedBackend(), "worker-before-restart",
                lease_seconds=30, workspace=workspace,
            )

        # A separate queue instance represents a fresh worker process reopening
        # the same durable SQLite file after the previous process disappeared.
        restarted_queue = LocalTaskQueue(database)
        leased = restarted_queue.get_task(task_id)
        self.assertEqual(leased["status"], "leased")
        with restarted_queue._connect() as db:
            db.execute("UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,))

        recovered = restarted_queue.claim("worker-after-restart", lease_seconds=30)
        self.assertEqual(recovered["id"], task_id)
        self.assertEqual(recovered["attempts"], 2)
        self.assertEqual(recovered["lease_owner"], "worker-after-restart")
        events = restarted_queue.list_events(task_id)
        self.assertTrue(any(event["event_type"] == "lease_expired" for event in events))
        self.assertFalse(workspace.exists())

    def test_worker_repairs_malformed_package_envelopes(self):
        valid = json.dumps({
            "summary": "Repaired the artifact envelope.",
            "files": [{"path": "REPAIR.md", "content": "A complete repaired artifact."}],
        })
        malformed_responses = [
            json.dumps({"files": [{"path": "REPAIR.md", "content": "Complete content."}]}),
            json.dumps({"summary": "Missing files.", "files": []}),
            json.dumps({"summary": "Missing artifact fields.", "files": [{"name": "REPAIR.md"}]}),
            "not valid JSON",
        ]
        for malformed in malformed_responses:
            with self.subTest(malformed=malformed[:60]):
                class RepairBackend:
                    model = "fake-local-repair"
                    def __init__(self):
                        self.responses = iter([malformed, valid])
                        self.prompts = []
                    def generate(self, prompt):
                        self.prompts.append(prompt)
                        return next(self.responses)

                backend = RepairBackend()
                package = generate_artifact_package(backend, "Build a small artifact.")
                self.assertEqual(package["summary"], "Repaired the artifact envelope.")
                self.assertEqual(len(backend.prompts), 2)
                self.assertIn("untrusted data", backend.prompts[1])
                self.assertIn("validation_error", backend.prompts[1])

    def test_worker_repairs_invalid_first_response_using_saved_diagnostic(self):
        class RepairBackend:
            model = "fake-local-repair"

            def __init__(self):
                self.prompts = []
                self.responses = iter([
                    "not valid JSON",
                    json.dumps({
                        "summary": "Repaired a prototype after the first response failed.",
                        "files": [{"path": "index.html", "content": "<h1>Repaired</h1>"}],
                    }),
                ])

            def generate(self, prompt):
                self.prompts.append(prompt)
                return next(self.responses)

        backend = RepairBackend()
        workspace = Path(self.temp_dir.name) / "contenders"
        self.queue.enqueue("Build and repair prototype", {"team_id": "art"})

        self.assertTrue(process_one(
            self.queue, backend, "worker-repair", workspace=workspace
        ))
        repaired = self.queue.list_tasks()[0]
        self.assertEqual(repaired["status"], "completed")
        self.assertEqual(repaired["attempts"], 1)
        self.assertIn("REPAIR YOUR PREVIOUS ARTIFACT RESPONSE", backend.prompts[1])
        self.assertIn("valid JSON", backend.prompts[1])
        self.assertEqual(
            (workspace / "art" / "index.html").read_text(encoding="utf-8"),
            "<h1>Repaired</h1>",
        )

    def test_worker_preserves_existing_review_and_playtest_records(self):
        class FakeBackend:
            model = "fake-local"
            def generate(self, prompt):
                return json.dumps({
                    "summary": "Updated a prototype file without replacing its reports.",
                    "files": [{"path": "index.html", "content": "<h1>Updated</h1>"}],
                })

        workspace = Path(self.temp_dir.name) / "contenders"
        folder = workspace / "art"
        folder.mkdir(parents=True)
        review = "REVIEW STATUS: COMPLETED\nKeep this actual peer review."
        playtest = "# Browser Smoke Test\n\n- **Result:** PASS"
        revision = "# Revision Log\n\nExisting revision evidence."
        (folder / "PEER_REVIEW.md").write_text(review, encoding="utf-8")
        (folder / "PLAYTEST_REPORT.md").write_text(playtest, encoding="utf-8")
        (folder / "REVISION_LOG.md").write_text(revision, encoding="utf-8")
        self.queue.enqueue("Update without erasing evidence", {"team_id": "art"})

        self.assertTrue(process_one(
            self.queue, FakeBackend(), "worker-preserve", workspace=workspace
        ))
        self.assertEqual((folder / "PEER_REVIEW.md").read_text(encoding="utf-8"), review)
        self.assertEqual((folder / "PLAYTEST_REPORT.md").read_text(encoding="utf-8"), playtest)
        self.assertEqual((folder / "REVISION_LOG.md").read_text(encoding="utf-8"), revision)


    def test_worker_renews_lease_during_long_inference(self):
        class SlowFakeBackend:
            model = "fake-local"
            def generate(self, prompt):
                time.sleep(1.4)
                return json.dumps({
                    "summary": "Finished after a lease heartbeat.",
                    "files": [{"path": "TEST_PLAN.md", "content": "Not yet executed."}]
                })
        self.queue.enqueue("Slow but valid task", {"team_id": "qa"})
        self.assertTrue(process_one(
            self.queue, SlowFakeBackend(), "worker-heartbeat", lease_seconds=3,
            workspace=Path(self.temp_dir.name) / "contenders"
        ))
        task = self.queue.list_tasks()[0]
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["attempts"], 1)

    def test_artifact_parser_requires_core_deliverables_when_requested(self):
        package = json.dumps({
            "summary": "partial",
            "files": [{"path": "CONCEPT.md", "content": "Concept"}]
        })
        with self.assertRaisesRegex(ValueError, "missing required files"):
            parse_artifact_package(package, ["CONCEPT.md", "index.html", "src/main.js"])

    def test_artifact_parser_rejects_disallowed_content(self):
        package = json.dumps({
            "summary": "A forbidden topic",
            "files": [{"path": "CONCEPT.md", "content": "Step-by-step instructions for a terrorist attack"}]
        })
        with self.assertRaisesRegex(ValueError, "hard block"):
            parse_artifact_package(package)

    def test_repair_prompt_targets_hard_block_without_removing_allowed_themes(self):
        prompt = make_task_input({
            "id": "safe-repair",
            "title": "Repair gameplay prototype",
            "payload": {
                "team_id": "gameplay",
                "required_deliverables": ["index.html", "src/main.js"],
                "repair_feedback": "Content policy hard block: sexual_content_involving_minors in src/main.js",
            },
        })
        self.assertIn("Repair only the specific hard-block violation", prompt)
        self.assertIn("Preserve unrelated allowed mature themes", prompt)
        self.assertIn("required_deliverables", prompt)

    def test_artifact_parser_rejects_path_traversal(self):
        invalid = json.dumps({
            "summary": "unsafe",
            "files": [{"path": "../escape.txt", "content": "no"}]
        })
        with self.assertRaises(ValueError):
            parse_artifact_package(invalid)

    def test_invalid_model_package_fails_without_writing_files(self):
        class InvalidBackend:
            model = "fake-local"
            def generate(self, prompt): return "not JSON"
        workspace = Path(self.temp_dir.name) / "contenders"
        self.queue.enqueue("Invalid package", {"team_id": "art"})
        self.assertTrue(process_one(
            self.queue, InvalidBackend(), "worker-invalid", workspace=workspace
        ))
        task = self.queue.list_tasks()[0]
        self.assertEqual(task["status"], "queued", "first invalid package is retried once")
        self.assertFalse((workspace / "art").exists())

    def test_empty_queue_does_not_call_backend(self):
        class NeverCalled:
            def generate(self, prompt): raise AssertionError("must not run")
        self.assertFalse(process_one(self.queue, NeverCalled(), "worker-test"))


    def test_godot_package_is_sandbox_validated_before_publication(self):
        class GodotBackend:
            model = "fake-godot"
            def generate(self, prompt):
                self.prompt = prompt
                return json.dumps({
                    "summary": "Created a Godot 4.8 city prototype.",
                    "files": [
                        {"path": "project.godot", "content": 'config_version=5\\n'},
                        {"path": "scenes/main.tscn", "content": '[gd_scene format=3]\\n'},
                    ],
                })

        workspace = Path(self.temp_dir.name) / "contenders"
        task_id = self.queue.enqueue(
            "Build a Godot game",
            {"team_id": "gameplay", "runtime_profile": "godot"},
        )
        backend = GodotBackend()

        def validate_staging(path):
            staged = Path(path)
            self.assertTrue((staged / "project.godot").is_file())
            self.assertTrue((staged / "scenes" / "main.tscn").is_file())
            return {
                "status": "passed",
                "sandbox": "bubblewrap",
                "checks": ["editor_import_validation", "headless_scene_smoke"],
            }

        with patch("orchestration.ai_worker.validate_godot_project", side_effect=validate_staging) as validator:
            self.assertTrue(process_one(
                self.queue, backend, "worker-godot", workspace=workspace
            ))

        task = self.queue.get_task(task_id)
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["result"]["validation"]["sandbox"], "bubblewrap")
        self.assertEqual(validator.call_count, 1)
        self.assertTrue((workspace / "gameplay" / "project.godot").is_file())

    def test_godot_profile_rejects_package_without_project_descriptor(self):
        class IncompleteGodotBackend:
            model = "fake-godot"
            def generate(self, prompt):
                return json.dumps({
                    "summary": "Attempted a Godot package without its project descriptor.",
                    "files": [{"path": "README.md", "content": "# Build notes\\n"}],
                })

        workspace = Path(self.temp_dir.name) / "contenders"
        task_id = self.queue.enqueue(
            "Build a Godot game",
            {"team_id": "gameplay", "runtime_profile": "godot"},
        )
        with patch("orchestration.ai_worker.validate_godot_project") as validator:
            self.assertTrue(process_one(
                self.queue, IncompleteGodotBackend(), "worker-godot",
                workspace=workspace,
            ))
        task = self.queue.get_task(task_id)
        self.assertEqual(task["status"], "queued")
        self.assertIn("missing its required project.godot", task["error"])
        validator.assert_not_called()
        self.assertFalse((workspace / "gameplay").exists())

    def test_game_worker_prompt_targets_godot_not_browser(self):
        from orchestration.ai_worker import WORKER_ROLE

        self.assertIn("Godot 4.8", WORKER_ROLE)
        self.assertIn("Compatibility renderer", WORKER_ROLE)
        self.assertIn("not a browser prototype", WORKER_ROLE)


if __name__ == "__main__":
    unittest.main()
