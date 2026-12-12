(function(g){"use strict";
const periods=[[1950,1973],[1973,1989],[1989,2000],[2000,2008],[2008,2013],[2013,2019],[2019,2023]];
function series(m,c,v){const i=m.row_layout.indexOf(v);if(i<2||i>=44)throw Error("variable");return c.rows.map(r=>[r[0],r[i]])}
function membership(m,ctx,code,year){const iso=m.context.map[code];if(!iso||year>m.context.through)return null;const date=year+"-12-31";return ctx.records.filter(e=>e.entity[0]===iso&&e.start<=date&&(!e.end_exclusive||date<e.end_exclusive)).map(e=>e.id)}
function compare(m,c){const rows=new Map(series(m,c,"rgdpna"));return periods.map(([a,b])=>[a,b,rows.get(a)>0&&rows.get(b)>0?100*(Math.pow(rows.get(b)/rows.get(a),1/(b-a))-1):null])}
function select(m,p,code){const expected=m.countries.find(x=>x.code===code),c=p.countries.find(x=>x.code===code);if(!expected||!c||c.rows.length!==74||c.rows.some((r,i)=>r.length!==m.row_layout.length||r[0]!==1950+i))throw Error("panel shape");return c}
const api={series,membership,compare,select};if(typeof module!=="undefined")module.exports=api;else g.AtlasPwtWorld=api;
})(typeof globalThis!=="undefined"?globalThis:this);
