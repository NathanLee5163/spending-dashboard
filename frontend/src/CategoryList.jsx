import TransactionList from "./TransactionList.jsx";
import { formatMoney } from "./format.js";

// Each category with its total. Click one to see its purchases.
export default function CategoryList({ month }) {
  const purchases = month.transactions.filter((t) => t.kind === "purchase");
  const refunds = month.transactions.filter((t) => t.kind === "refund");
  const categories = Object.entries(month.categories); // [["Groceries", 80], ...]
  const biggest = Math.max(...Object.values(month.categories));

  return (
    <section>
      <h3>By category</h3>
      {categories.length === 0 && <p className="muted">No purchases this month.</p>}

      {categories.map(([name, total]) => (
        <details key={name}>
          <summary>
            <span>{name}</span>
            <span>{formatMoney(total)}</span>
            {/* The biggest category fills the bar, and the rest compare to it */}
            <span className="bar" style={{ width: `${(100 * total) / biggest}%` }} />
          </summary>
          <TransactionList transactions={purchases.filter((t) => t.category === name)} showDate />
        </details>
      ))}

      {/* Refunds are shown on their own and never subtracted from spending */}
      {refunds.length > 0 && (
        <details>
          <summary>
            <span>Refunds</span>
            <span>+{formatMoney(month.refunded)}</span>
          </summary>
          <TransactionList transactions={refunds} showDate />
        </details>
      )}
    </section>
  );
}
