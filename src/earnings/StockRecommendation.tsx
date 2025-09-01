import React, { useState } from "react";

interface Recommendation {
  avg_volume: boolean;
  iv30_rv30: boolean;
  ts_slope_0_45: boolean;
  expected_move?: string;
}

export const StockRecommendation: React.FC = () => {
  const [symbol, setSymbol] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Recommendation | string | null>(null);

  const handleSubmit = async () => {
    setLoading(true);
    setResult(null);
    try {
      const res = await fetch("http://127.0.0.1:8000/recommendation", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbol: symbol.trim().toUpperCase() }),
      });
      const data = await res.json();
      setResult(data.error ? data.error : data);
    } catch (err) {
      setResult("Error connecting to backend");
    } finally {
      setLoading(false);
    }
  };

  const renderResult = () => {
    if (!result) return null;
    if (typeof result === "string") return <p>{result}</p>;

    const { avg_volume, iv30_rv30, ts_slope_0_45, expected_move } = result;

    let title = "Avoid";
    let titleColor = "#800000";

    if (avg_volume && iv30_rv30 && ts_slope_0_45) {
      title = "Recommended";
      titleColor = "#006600";
    } else if (ts_slope_0_45 && ((avg_volume && !iv30_rv30) || (iv30_rv30 && !avg_volume))) {
      title = "Consider";
      titleColor = "#ff9900";
    }

    return (
      <div>
        <p style={{ color: titleColor, fontWeight: "bold" }}>{title}</p>
        <p style={{ color: avg_volume ? "#006600" : "#800000" }}>avg_volume: {avg_volume ? "PASS" : "FAIL"}</p>
        <p style={{ color: iv30_rv30 ? "#006600" : "#800000" }}>iv30_rv30: {iv30_rv30 ? "PASS" : "FAIL"}</p>
        <p style={{ color: ts_slope_0_45 ? "#006600" : "#800000" }}>ts_slope_0_45: {ts_slope_0_45 ? "PASS" : "FAIL"}</p>
        <p style={{ color: "blue" }}>Expected Move: {expected_move}</p>
      </div>
    );
  };

  return (
    <div>
      <label>
        Enter Stock Symbol:{" "}
        <input
          type="text"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
          placeholder="e.g., AAPL"
        />
      </label>
      <button onClick={handleSubmit} disabled={loading || !symbol.trim()}>
        {loading ? "Loading..." : "Submit"}
      </button>
      <div style={{ marginTop: "1rem" }}>{renderResult()}</div>
    </div>
  );
};
