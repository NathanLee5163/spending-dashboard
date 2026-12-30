import { useEffect, useState } from "react";

// Shows how much was spent in December 2026
export default function App() {
  const [month, setMonth] = useState(null); // the API's answer, once it arrives
  const [failed, setFailed] = useState(false);

  // Ask the API once, when the page first opens
  useEffect(() => {
    async function loadMonth() {
      try {
        const response = await fetch("/api/months/2026/12");
        if (!response.ok) throw new Error(`The API answered ${response.status}`);
        setMonth(await response.json());
      } catch (error) {
        console.error(error);
        setFailed(true);
      }
    }
    loadMonth();
  }, []);

  if (failed) return <p>Can't load your spending. Are the API and database running?</p>;
  if (!month) return <p>Loading...</p>;

  return (
    <main>
      <h1>December 2026</h1>
      <p>You spent ${month.spent.toFixed(2)}</p>
    </main>
  );
}
