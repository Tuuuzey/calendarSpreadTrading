import React, { useState } from "react";
import EarningsForCompanyApi from "./EarningsForCompanyApi";

const Earnings: React.FC = () => {
  const [symbol, setSymbol] = useState<string>("");
  const [submittedSymbol, setSubmittedSymbol] = useState<string | null>(null);

  const handleSubmit = () => {
    if (symbol.trim() !== "") {
      setSubmittedSymbol(symbol.trim().toUpperCase());
    }
  };

  return (
    <div>
      <label>
        Enter stock symbol:{" "}
        <input 
          type="text" 
          value={symbol} 
          onChange={(e) => setSymbol(e.target.value)} 
        />
      </label>
      <button type="button" onClick={handleSubmit}>Submit</button>

      {submittedSymbol && <EarningsForCompanyApi symbol={submittedSymbol} />}
    </div>
  );
};

export default Earnings;
