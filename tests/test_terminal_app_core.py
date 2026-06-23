import unittest
from pathlib import Path

import terminal_app


class TerminalAppCoreTests(unittest.TestCase):
    def test_real_model_top3_strict_flow(self):
        instance_path = Path("Instances/MSLIB_Set1_1.msrcp")
        instance = terminal_app.parse_instance(instance_path)

        feasibility = terminal_app.run_static_feasibility(instance)
        self.assertTrue(feasibility["is_feasible"])

        artifact = terminal_app.load_model_artifact()
        feature_vector = terminal_app.extract_feature_vector(
            instance_path, artifact.get("feature_names")
        )
        self.assertEqual(feature_vector.shape, (1, 52))

        scores = terminal_app.predict_rule_scores(artifact, feature_vector)
        ranked = terminal_app.ranked_scores(scores)
        self.assertEqual(len(ranked), 11)

        top3 = terminal_app.top_rules(scores, 3)
        self.assertEqual(top3, ["SPT", "MSLF", "MNSLK"])

        rows = terminal_app.run_recommended_rules(instance, top3, scores)
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(row["valid"] for row in rows))

        summary = terminal_app.top_k_summary(rows)
        self.assertEqual(summary["tested"], 3)
        self.assertEqual(summary["avoided"], 8)
        self.assertEqual(summary["best_rule"], "SPT")
        self.assertEqual(summary["best_makespan"], 135.0)

    def test_missing_model_artifact_has_clear_error(self):
        with self.assertRaises(terminal_app.DemoModelMissingError) as context:
            terminal_app.load_model_artifact(Path("does/not/exist.joblib"))
        self.assertIn("Artefact modele introuvable", str(context.exception))


if __name__ == "__main__":
    unittest.main()
