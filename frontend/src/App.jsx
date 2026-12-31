import { useEffect, useState } from "react";
import Calendar from "./Calendar.jsx";
import CategoryList from "./CategoryList.jsx";
import UploadForm from "./UploadForm.jsx";
import { formatMoney } from "./format.js";

// The whole page. It gets one month from the API and hands it to the other parts.
export default function App() {
  const [date, setDate] = useState(new Date()); // any day in the month we show
  const [month, setMonth] = useState(null); // the API's answer, once it arrives
  const [failed, setFailed] = useState(false);

  // Ask the API when the page opens, and again each time the date changes
  useEffect(() => {
    let outdated = false; // true once a different month is chosen

    async function loadMonth() {
      try {
        // JavaScript counts months from 0, so December is 11
        const response = await fetch(`/api/months/${date.getFullYear()}/${date.getMonth() + 1}`);
        if (!response.ok) throw new Error(`The API answered ${response.status}`);
        const answer = await response.json();
        if (!outdated) setMonth(answer);
      } catch (error) {
        console.error(error);
        if (!outdated) setFailed(true);
      }
    }
    loadMonth();

    return () => {
      outdated = true;
    };
  }, [date]);

  // Clear the old month, then load the new one
  function showMonth(newDate) {
    setMonth(null);
    setFailed(false);
    setDate(newDate);
  }

  // -1 goes back a month and 1 goes forward. Date handles the change of year.
  function changeMonth(step) {
    showMonth((old) => new Date(old.getFullYear(), old.getMonth() + step, 1));
  }

  // Show the newest month in the file. latest is text like "2026-12-01"
  function handleUploaded(latest) {
    // Without a time, JavaScript reads the date as UTC, which is the day before in the US
    showMonth(new Date(`${latest}T00:00`));
  }

  return (
    <main>
      <header>
        <h1>Spending Dashboard</h1>
        <UploadForm onUploaded={handleUploaded} />
      </header>

      <div className="month-picker">
        <h2>{date.toLocaleDateString("en-US", { month: "long", year: "numeric" })}</h2>
        <button onClick={() => changeMonth(-1)}>Previous</button>
        <button onClick={() => changeMonth(1)}>Next</button>
      </div>

      {failed && <p role="alert">Can't load your spending. Are the API and database running?</p>}
      {!failed && !month && <p className="loading">Loading…</p>}
      {month && (
        <div className="fade-in">
          <p className="total">
            <strong>{formatMoney(month.spent)}</strong> spent
          </p>
          <div className="panels">
            <Calendar date={date} month={month} />
            <CategoryList month={month} />
          </div>
        </div>
      )}
    </main>
  );
}
