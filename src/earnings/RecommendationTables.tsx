import React, { useState } from "react";

interface Recommendation {
  avg_volume: boolean;
  iv30_rv30: boolean;
  ts_slope_0_45: boolean;
  expected_move?: string;
}

interface StockRecommendationProps {
  onAdd: (symbol: string, category: "recommended" | "consider") => void;
}

const StockRecommendation: React.FC<StockRecommendationProps> = ({ onAdd }) => {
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
      const data: Recommendation | { error: string } = await res.json();
      if ("error" in data) {
        setResult(data.error);
      } else {
        setResult(data);

        // określenie kategorii
        const { avg_volume, iv30_rv30, ts_slope_0_45 } = data;
        if (avg_volume && iv30_rv30 && ts_slope_0_45) {
          onAdd(symbol.trim().toUpperCase(), "recommended");
        } else if (ts_slope_0_45 && ((avg_volume && !iv30_rv30) || (iv30_rv30 && !avg_volume))) {
          onAdd(symbol.trim().toUpperCase(), "consider");
        }
      }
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

const RecommendationTables: React.FC<{
  recommended: string[];
  consider: string[];
}> = ({ recommended, consider }) => {
  return (
    <div style={{ display: "flex", gap: "2rem", marginTop: "2rem" }}>
      <div>
        <h3>Recommended</h3>
        <table border={1} cellPadding={5}>
          <thead>
            <tr>
              <th>Symbol</th>
            </tr>
          </thead>
          <tbody>
            {recommended.length === 0 ? (
              <tr><td>-</td></tr>
            ) : (
              recommended.map(sym => <tr key={sym}><td>{sym}</td></tr>)
            )}
          </tbody>
        </table>
      </div>

      <div>
        <h3>Consider</h3>
        <table border={1} cellPadding={5}>
          <thead>
            <tr>
              <th>Symbol</th>
            </tr>
          </thead>
          <tbody>
            {consider.length === 0 ? (
              <tr><td>-</td></tr>
            ) : (
              consider.map(sym => <tr key={sym}><td>{sym}</td></tr>)
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const StockDashboard: React.FC = () => {
  const [recommended, setRecommended] = useState<string[]>([]);
  const [consider, setConsider] = useState<string[]>([]);

  const handleAdd = (symbol: string, category: "recommended" | "consider") => {
    if (category === "recommended" && !recommended.includes(symbol)) {
      setRecommended(prev => [...prev, symbol]);
      // jeśli symbol był w consider, usuwamy go stamtąd
      setConsider(prev => prev.filter(s => s !== symbol));
    } else if (category === "consider" && !consider.includes(symbol)) {
      setConsider(prev => [...prev, symbol]);
      setRecommended(prev => prev.filter(s => s !== symbol));
    }
  };

  return (
    <div>
      <StockRecommendation onAdd={handleAdd} />
      <RecommendationTables recommended={recommended} consider={consider} />
    </div>
  );
};
