import { useEffect, useState } from "react";
import { api } from "../api";

// Minimal UI to:
// - list paged listings with filters
// - create a new listing
// - deactivate one

export default function ListingsPanel() {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(10);
  const [q, setQ] = useState("");
  const [includeInactive, setIncludeInactive] = useState(false);
  const [sortBy, setSortBy] = useState("created_at");
  const [order, setOrder] = useState("desc");

  const [items, setItems] = useState([]);
  const [err, setErr] = useState("");

  const [title, setTitle] = useState("Demo iPhone 13");
  const [description, setDescription] = useState("Used, good condition");
  const [price, setPrice] = useState(80000);
  const [imageUrl, setImageUrl] = useState("");

  const load = async () => {
    setErr("");
    try {
      const data = await api.listListings({
        page,
        size,
        q: q || undefined,
        include_inactive: includeInactive ? 1 : 0,
        sort_by: sortBy,
        order,
      });
      setItems(data || []);
    } catch (e) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, size, includeInactive, sortBy, order]);

  const create = async () => {
    setErr("");
    try {
      const payload = { title, description, price_cents: Number(price) };
      if (imageUrl.trim()) payload.image_url = imageUrl.trim();
      await api.createListing(payload);
      await load();
      alert("Created.");
    } catch (e) {
      alert(`Create failed: ${e.message}`);
    }
  };

  const deactivate = async (id) => {
    try {
      await api.deactivateListing(id);
      await load();
    } catch (e) {
      alert(`Deactivate failed: ${e.message}`);
    }
  };

  return (
    <div style={{ border: "1px solid #ddd", padding: 12, borderRadius: 8, marginBottom: 16 }}>
      <h3>Listings</h3>

      <div style={{ display: "grid", gap: 8, gridTemplateColumns: "repeat(auto-fit,minmax(180px,1fr))" }}>
        <label>Page <input type="number" value={page} onChange={(e) => setPage(+e.target.value || 1)} /></label>
        <label>Size <input type="number" value={size} onChange={(e) => setSize(+e.target.value || 10)} /></label>
        <label>Search (q) <input value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <label>Include inactive <input type="checkbox" checked={includeInactive} onChange={(e) => setIncludeInactive(e.target.checked)} /></label>
        <label>Sort by
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="created_at">created_at</option>
            <option value="price_cents">price_cents</option>
          </select>
        </label>
        <label>Order
          <select value={order} onChange={(e) => setOrder(e.target.value)}>
            <option value="desc">desc</option>
            <option value="asc">asc</option>
          </select>
        </label>
        <button onClick={load}>Reload</button>
      </div>

      {err && <div style={{ color: "crimson", marginTop: 8 }}>Error: {err}</div>}

      <ul style={{ marginTop: 8 }}>
        {items.map((it) => (
          <li key={it.id} style={{ padding: 8, borderBottom: "1px solid #eee" }}>
            <div><b>#{it.id}</b> {it.title} — ${ (it.price_cents/100).toFixed(2) } {it.is_active ? "" : "(inactive)"}</div>
            <div style={{ fontSize: 12, opacity: 0.7 }}>
              seller:{it.seller_id} · created:{it.created_at} {it.deactivated_at ? `· deactivated:${it.deactivated_at}` : ""}
            </div>
            <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
              <button onClick={() => deactivate(it.id)}>Deactivate</button>
            </div>
          </li>
        ))}
      </ul>

      <h4 style={{ marginTop: 16 }}>Create Listing</h4>
      <div style={{ display: "grid", gap: 8 }}>
        <label>Title <input value={title} onChange={(e) => setTitle(e.target.value)} /></label>
        <label>Description <input value={description} onChange={(e) => setDescription(e.target.value)} /></label>
        <label>Price (cents) <input type="number" value={price} onChange={(e) => setPrice(+e.target.value || 0)} /></label>
        <label>Image URL <input value={imageUrl} onChange={(e) => setImageUrl(e.target.value)} /></label>
        <button onClick={create}>Create</button>
      </div>
    </div>
  );
}
