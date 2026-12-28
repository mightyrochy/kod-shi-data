(() => {
  const packed = "__ПОШУК_РЕЧЕЙ__";
  const packedMen = "__ПОШУК_ЧОЛОВІКА__";
  const files = {};
  for(const [name, data] of [["catalog.json.gz", packed], ["catalog-men.json.gz", packedMen]])
    if(data && data[0] !== "_") files[name] = "data:application/gzip;base64," + data;
  if(Object.keys(files).length) window.MirrorFiles = files;
})();
