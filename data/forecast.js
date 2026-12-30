// Forecast of the monthly model count, made with Chronos-3 by
// experiments/chronos3-forecast/forecast.py (local, not in the repository).
// Read by assets/js/timeline.js. A model's forecast, not observed data.

window.FORECAST_DATA = {
  "model": "amazon/chronos-3-large",
  "model_url": "https://huggingface.co/amazon/chronos-3-large",
  "run_date": "2026-12-30",
  "settings": "zero-shot, no covariates, no text, CPU",
  "history_months": 39,
  "history_end": "2026-12",
  "quantile_low": 0.1,
  "quantile_high": 0.9,
  "months": [
    {
      "month": "2027-01",
      "median": 165.0,
      "low": 158.0,
      "high": 175.0
    },
    {
      "month": "2027-02",
      "median": 181.0,
      "low": 168.0,
      "high": 201.0
    },
    {
      "month": "2027-03",
      "median": 198.0,
      "low": 179.0,
      "high": 228.0
    }
  ]
};
