import React, { useEffect, useState } from "react";

interface Earnings {
  date: string;
}

interface Props {
  symbol: string;
}

const EarningsForCompanyApi: React.FC<Props> = ({ symbol }) => {
  const [nextEarningDate, setNextEarningDate] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const apiKey = import.meta.env.VITE_EARNINGS_API;
  useEffect(() => {
    const fetchEarnings = async () => {
      try {
        const today = new Date();
        const from = today.toISOString().split("T")[0];
        
        const toDate = new Date();
        toDate.setDate(today.getDate() + 15);
        const to = toDate.toISOString().split("T")[0];

        const url = `https://finnhub.io/api/v1/calendar/earnings?from=${from}&to=${to}&symbol=${symbol}&token=${apiKey}`;
        const response = await fetch(url);
        if (!response.ok) throw new Error("Error fetching data");

        const data = await response.json();

        if (data.earningsCalendar && data.earningsCalendar.length > 0) {
          const nextEarning: Earnings = data.earningsCalendar[0];
          setNextEarningDate(nextEarning.date);
        } else {
          setNextEarningDate(null);
        }
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchEarnings();
  }, [symbol, apiKey]);

  if (loading) return <p>Loading data...</p>;
  if (error) return <p>Error: {error} or wait 60 seconds</p>;
  if (!nextEarningDate) return <p>No upcoming earnings found for {symbol} in the next 15 days.</p>;

  return (
    <div>
      <p>Next earnings announcement for {symbol} - {nextEarningDate}</p>
    </div>
  );
};

export default EarningsForCompanyApi;
