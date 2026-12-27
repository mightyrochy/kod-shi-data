"use strict";

// Фід, вкладений у робочу HTML-збірку: полиця каталогу й річ за ід. Пошук за її словами — ядро (`find_item`).
// Ідентифікатори збігаються з ідентифікаторами рушія.
window.MirrorIndex = (() => {
  const initialCount = 28890; // Значення з build_index.py.
  const assetName = "catalog.json.gz";
  function unavailable(reason) {
    const error = new Error(reason);
    error.name = "MirrorCatalogueError";
    return error;
  }
  async function openSnapshot() {
    let response;
    try {
      /* викладена сторінка везе індекс файлом поруч (`ФАЙЛИ_ПОКАЗУ_П`), зібрана — у собі */
      response = ФАЙЛИ_ПОКАЗУ_П ? await fetch(ФАЙЛИ_ПОКАЗУ_П.пошук, {cache: "force-cache"})
        : await fetch(window.MirrorFiles?.[assetName] || assetName);
    } catch {
      throw unavailable("Не вдалося завантажити каталог. Відкрий сайт або автономний файл Люстерка й повтори пошук.");
    }
    if (!response.ok) throw unavailable("Не вдалося завантажити каталог. Спробуй ще раз.");
    const bytes = new Uint8Array(await response.arrayBuffer());
    let json;
    try {
      if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
        if (typeof DecompressionStream !== "function") throw unavailable("Для пошуку в каталозі потрібна новіша версія браузера.");
        const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
        json = await new Response(stream).json();
      } else {
        // HTTP-сервер може розпакувати gzip у шарі Content-Encoding.
        json = JSON.parse(new TextDecoder().decode(bytes));
      }
    } catch(error) {
      if (error?.name === "MirrorCatalogueError") throw error;
      throw unavailable("Не вдалося прочитати каталог. Спробуй повторно відкрити Люстерко.");
    }
    if (!json.meta || !Array.isArray(json.rows) || json.rows.length !== json.meta.count) {
      throw unavailable("Файл каталогу неповний. Відкрий його повторно.");
    }
    const byId = new Map();
    for (const row of json.rows) {
      byId.set(row[0],row);
      const split = row[0].indexOf("@");
      if (split > 0) byId.set(row[0].slice(0,split),row);
    }
    return {rows:json.rows,meta:json.meta,byId};
  }
  let loaded, loading;
  function store() {
    if (loaded) return Promise.resolve(loaded);
    if (!loading) {
      loading = openSnapshot().then(db => { loaded=db; return db; }).finally(() => { loading=null; });
    }
    return loading;
  }
  function asProduct(row) {
    if (!row) return null;
    const [id,name,slot,slotLabel,shop,price,color,hue,url,photos,tagText,material,available,sourceDate,inEngine] = row;
    return {id,offerId:id.split("@")[0],name,slot,slotLabel,shop,price,currency:"UAH",color,hue,url,
      image:photos[0] || "",photos:[...photos],tags:tagText.split(" ").filter(Boolean),material,available,sourceDate,inEngine};
  }
  async function get(id) {
    if (typeof id !== "string" || !id) return null;
    const db=await store();
    return asProduct(db.byId.get(id));
  }
  // Без очікування: рядок каталогу, null — такого нема, undefined — індекс ще не прочитано.
  function now(id) { return loaded ? asProduct(loaded.byId.get(id)) : undefined; }
  function naturalInteger(value, fallback, maximum) {
    if (value==null || !Number.isFinite(Number(value))) return fallback;
    return Math.min(maximum,Math.max(0,Math.floor(Number(value))));
  }
  // Полиця показує лише те, що бере стилістка (`inEngine`); решту `get` знаходить для збереженого.
  // Одна перестановка на відкриття. Наступні порції читають той самий список.
  function shelfRows(db, seed) {
    if (db.shelf?.seed===seed) return db.shelf.rows;
    const rows=db.rows.filter(row=>row[14]);
    let state=seed;
    for (let i=rows.length-1;i>0;i--) {
      // Mulberry32 із 32-бітним станом і перемішування Фішера—Єйтса.
      state=(state+0x6d2b79f5)>>>0;
      let value=Math.imul(state^(state>>>15),state|1);
      value^=value+Math.imul(value^(value>>>7),value|61);
      const j=Math.floor(((value^(value>>>14))>>>0)/2**32*(i+1));
      [rows[i],rows[j]]=[rows[j],rows[i]];
    }
    db.shelf={seed,rows};
    return rows;
  }
  async function shelf({offset,limit,seed}={}) {
    const db=await store();
    const from=naturalInteger(offset,0,Number.MAX_SAFE_INTEGER);
    const count=naturalInteger(limit,36,500);
    const rows=shelfRows(db,(seed||0)>>>0);
    return {results:rows.slice(from,from+count).map(asProduct),total:rows.length,offset:from,limit:count};
  }
  return {shelf,get,now,ready:()=>store().then(()=>{}),get count(){return loaded?.meta.count || initialCount;},get metadata(){return loaded?.meta || null;}};
})();
