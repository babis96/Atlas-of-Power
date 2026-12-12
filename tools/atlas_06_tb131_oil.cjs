"use strict";
function oil(text,frequency){
 if(!["annual","monthly"].includes(frequency))throw Error("Invalid frequency");
 const rows=text.replace(/\r\n/g,"\n").split("\n");if(rows.at(-1)==="")rows.pop();if(rows.shift()!=="Date,Price")throw Error("Unexpected oil header");
 let prior="",out=[];
 for(const line of rows){const m=/^(\d{4})-(\d{2})-(\d{2}),(-?\d+(?:\.\d+)?)$/.exec(line);if(!m)throw Error("Invalid source cell");const [,y,mo,day,raw]=m;
 if(+y<1900||+y>2026||+mo<1||+mo>12||(frequency==="annual"?(mo!=="06"||day!=="30"):day!=="15"))throw Error("Invalid period marker");
 const period=frequency==="annual"?y:y+"-"+mo;if(period<=prior)throw Error("Non-increasing source periods");prior=period;
 const value=Number(raw);if(!Number.isFinite(value))throw Error("Invalid numeric value");
 out.push({year:+y,period,raw,value,state:"reported_value",source_date:y+"-"+mo+"-"+day,flag:frequency==="annual"&&y==="1987"?"Annual source average; Brent starts May 1987, see source":"Source period average; date field is a period marker"});
 }return out;
}
module.exports={oil};
