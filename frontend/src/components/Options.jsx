export default function Options({ items, value, counts, onPick }) {
  return (
    <div className="opts">
      {items.map((name) => (
        <button
          key={name}
          type="button"
          className="opt"
          aria-pressed={value === name}
          onClick={() => onPick(name)}
        >
          <span>{name}</span>
          <span className="n">{counts[name]}</span>
        </button>
      ))}
    </div>
  )
}
