const recommendations = [
  {
    type: "Restaurant",
    name: "Juniper & Rye",
    location: "Portland, Oregon",
    description: "Seasonal dishes, a relaxed atmosphere, and a menu made for sharing.",
    match: "98% match",
    price: "$$",
    accent: "bg-emerald-100 text-emerald-800",
    initial: "J",
  },
  {
    type: "Boutique hotel",
    name: "The Alder House",
    location: "Copenhagen, Denmark",
    description: "A thoughtful city stay with warm interiors and a neighborhood feel.",
    match: "96% match",
    price: "$$$",
    accent: "bg-sky-100 text-sky-800",
    initial: "A",
  },
  {
    type: "Restaurant",
    name: "Sunday Table",
    location: "Brooklyn, New York",
    description: "Comforting, locally sourced favorites in a lively, welcoming space.",
    match: "94% match",
    price: "$$",
    accent: "bg-amber-100 text-amber-800",
    initial: "S",
  },
];

function App() {
  return (
    <div className="min-h-screen bg-stone-50 text-stone-900">
      <header className="border-b border-stone-200 bg-white">
        <nav
          aria-label="Main navigation"
          className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5"
        >
          <a className="text-xl font-bold tracking-tight" href="#">
            good<span className="text-emerald-700">find</span>
          </a>
          <a
            className="text-sm font-medium text-stone-600 transition hover:text-emerald-700"
            href="#recommendations"
          >
            Discover
          </a>
        </nav>
      </header>

      <main>
        <section className="mx-auto max-w-6xl px-6 pb-16 pt-20 sm:pt-28">
          <p className="mb-5 text-sm font-semibold uppercase tracking-[0.18em] text-emerald-700">
            Places picked for you
          </p>
          <h1 className="max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-6xl">
            Find your next
            <span className="text-emerald-700"> favorite place.</span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-stone-600">
            Discover restaurants and stays that fit your taste, with a little help
            from AI.
          </p>
          <a
            className="mt-8 inline-flex rounded-full bg-emerald-700 px-6 py-3 text-sm font-semibold text-white transition hover:bg-emerald-800"
            href="#recommendations"
          >
            Explore recommendations
          </a>
        </section>

        <section
          aria-labelledby="recommendations-title"
          className="bg-white py-16 sm:py-20"
          id="recommendations"
        >
          <div className="mx-auto max-w-6xl px-6">
            <div className="mb-8 flex flex-wrap items-end justify-between gap-3">
              <div>
                <p className="text-sm font-medium text-emerald-700">A few good finds</p>
                <h2
                  className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl"
                  id="recommendations-title"
                >
                  Recommended for you
                </h2>
              </div>
              <p className="text-sm text-stone-500">Based on what you might love</p>
            </div>

            <div className="grid gap-5 md:grid-cols-3">
              {recommendations.map((place) => (
                <article
                  className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm"
                  key={place.name}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div
                      aria-hidden="true"
                      className={`flex size-11 items-center justify-center rounded-xl text-lg font-semibold ${place.accent}`}
                    >
                      {place.initial}
                    </div>
                    <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
                      {place.match}
                    </span>
                  </div>
                  <p className="mt-6 text-sm font-medium text-stone-500">
                    {place.type} <span aria-hidden="true">·</span> {place.price}
                  </p>
                  <h3 className="mt-1 text-xl font-semibold">{place.name}</h3>
                  <p className="mt-1 text-sm text-stone-500">{place.location}</p>
                  <p className="mt-4 text-sm leading-6 text-stone-600">
                    {place.description}
                  </p>
                </article>
              ))}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-stone-200 px-6 py-6 text-center text-sm text-stone-500">
        Find places that feel like you.
      </footer>
    </div>
  );
}

export default App;
