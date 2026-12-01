"""Report frozen-model test predictions without fitting or model selection."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import bootstrap
import csv
import hashlib
import json
from datetime import datetime, timezone
import joblib
import numpy as np
from sklearn.metrics import mean_absolute_error, f1_score


def main():
    model_path = ROOT / 'models/current.joblib'
    test_path = ROOT / 'data/processed/test.csv'
    bundle = joblib.load(model_path)
    with test_path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    test_hash = hashlib.sha256(test_path.read_bytes()).hexdigest()
    assert test_hash == bundle['metrics']['data_hashes']['test']
    pipe = bundle['pipeline']
    classes = np.asarray(pipe.classes_)
    probabilities = pipe.predict_proba([r['text'] for r in rows])
    predicted = probabilities @ classes
    labels = np.array([int(r['user_rating']) for r in rows])
    groups = []
    for name in sorted({r['work_name'] for r in rows}):
        mask = np.array([r['work_name'] == name for r in rows])
        actual, raw_prediction = float(labels[mask].mean()), float(predicted[mask].mean())
        estimator = bundle.get('aggregation_calibration')
        estimate = estimator.estimate(probabilities[mask]) if estimator is not None else None
        prediction = estimate['expected_rating'] if estimate and estimate['applied'] else raw_prediction
        groups.append(dict(
            work_name=name, n=int(mask.sum()), actual_mean_stars=actual,
            predicted_mean_stars=prediction, raw_predicted_mean_stars=raw_prediction,
            movie_calibration_applied=bool(estimate and estimate['applied']), actual_ten_point=2*actual,
            predicted_ten_point=2*prediction, signed_error_ten_point=2*(prediction-actual),
            actual_index=25*(actual-1), predicted_index=25*(prediction-1),
            review_star_mae=float(mean_absolute_error(labels[mask], predicted[mask])),
        ))
    report = dict(
        evaluated_at=datetime.now(timezone.utc).isoformat(),
        model_version=bundle['version'], model_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest(),
        test_sha256=test_hash, test_rows=len(rows), movies=groups,
        review_star_mae=float(mean_absolute_error(labels, predicted)),
        five_star_macro_f1=float(f1_score(labels, classes[probabilities.argmax(axis=1)], average='macro')),
        movie_mean_star_mae=float(np.mean([abs(g['predicted_mean_stars']-g['actual_mean_stars']) for g in groups])),
        protocol='Frozen current model evaluated without fitting, parameter changes or selection. '
                 'The same test set was previously evaluated for the baseline; this is a model-version comparison, not a newly collected blind test.',
        actual_score_definition='Arithmetic mean of user_rating in the exact test subset. '
                                'Ten-point score = 2 * mean stars. Index = 25 * (mean stars - 1). '
                                'These sample means are not the current platform-wide official movie ratings. '
                                'If enabled, movie prediction uses held-out-data distribution calibration; raw individual averages are reported separately.',
    )
    out = ROOT / 'data/reports'
    archive = out / 'test_evaluations'
    archive.mkdir(exist_ok=True)
    (archive / f"{bundle['version']}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'frozen_test_evaluation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    with (out / 'test_movie_score_comparison.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(groups[0]))
        writer.writeheader()
        writer.writerows(groups)
    with (out / 'test_review_predictions.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['comment_id', 'work_name', 'actual_stars', 'predicted_stars', 'predicted_index', 'model_version'])
        writer.writerows((r['comment_id'], r['work_name'], int(y), float(p), float(25*(p-1)), bundle['version']) for r,y,p in zip(rows,labels,predicted))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
