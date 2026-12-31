# aws-study-gate-questions

Chrome 拡張機能「Study Gate」が読み込む、AWS 認定試験の練習問題パックです。

- `clf/` … AWS Certified Cloud Practitioner (CLF-C02)
- `saa/` … 設計の判断問題。分野は AWS Certified Solutions Architect – Associate (SAA-C03) に合わせている

毎週日曜に、Claude の定期タスクが新しいパックを `clf/` と `saa/` に1つずつ追加します。
問題の形式とルールは [AUTHORING.md](AUTHORING.md)、検証は `python3 tools/validate.py clf` と `python3 tools/validate.py saa` です。

問題は AI が作成し、AWS 公式ドキュメントとの照合を経ていますが、公式教材ではありません。
