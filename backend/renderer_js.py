"""JavaScript assets inline for v10 renderer — matched to reference quality"""

REMINDERS_JS = """
function escapeHTML(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;')}
function computeReminders(startDateISO,items){
  return items.map(function(it){
    var d=new Date(startDateISO+'T00:00:00Z');
    d.setUTCDate(d.getUTCDate()-it.leadDays);
    return {item:it.item,leadDays:it.leadDays,deadline:d.toISOString().slice(0,10)};
  }).sort(function(a,b){return a.deadline<b.deadline?-1:a.deadline>b.deadline?1:0});
}
function renderChecklistHTML(reminders){
  var lis=reminders.map(function(r){
    return '<li class=\"todo-item\"><input type=\"checkbox\"> <span class=\"todo-deadline\">'+r.deadline+'前</span> <span class=\"todo-text\">'+escapeHTML(r.item)+'（建议提前'+r.leadDays+'天）</span></li>';
  }).join('');
  return '<ul class=\"pretrip-todo\">'+lis+'</ul>';
}
"""

MAP_JS = """
function buildNavLink(lat,lng,label){
  return 'geo:'+lat+','+lng+'?q='+lat+','+lng+'('+encodeURIComponent(label)+')';
}
function initTravelMap(elementId,points){
  var map=L.map(elementId);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{
    attribution:'&copy; OpenStreetMap contributors',maxZoom:19
  }).addTo(map);
  points.forEach(function(p,i){
    var icon=L.divIcon({
      className:'route-pin',
      html:'<span class=\"route-pin__num\">'+(i+1)+'</span>',
      iconSize:[28,28],iconAnchor:[14,14]
    });
    L.marker([p.lat,p.lng],{icon:icon}).addTo(map).bindPopup(
      '<b>'+(i+1)+'. '+escapeHTML(p.name)+'</b><br>'
      +(p.time?escapeHTML(p.time)+'<br>':'')
      +'<a href=\"'+buildNavLink(p.lat,p.lng,p.name)+'\">打开导航</a>'
    );
  });
  var coords=points.map(function(p){return [p.lat,p.lng];});
  if(coords.length>1){
    var ac=getComputedStyle(document.documentElement).getPropertyValue('--ac').trim()||'#2E7D32';
    // White halo underneath for contrast on any map background
    L.polyline(coords,{weight:6,color:'rgba(255,255,255,0.75)',opacity:1}).addTo(map);
    L.polyline(coords,{dashArray:'8 6',weight:3,color:ac,opacity:0.9}).addTo(map);
  }
  map.fitBounds(coords.length?coords:[[0,0]],{padding:[30,30]});
}
"""

REVEAL_JS = """
var io=new IntersectionObserver(function(es){
  es.forEach(function(e){if(e.isIntersecting)e.target.classList.add('in');});
},{threshold:0.08});
document.querySelectorAll('.reveal').forEach(function(el){io.observe(el);});
"""

INIT_JS = """
document.addEventListener('DOMContentLoaded',function(){
  if(typeof _remindersData!=='undefined' && document.getElementById('reminders-list')){
    var sd=_startDate||new Date().toISOString().slice(0,10);
    var computed=computeReminders(sd,_remindersData);
    document.getElementById('reminders-list').innerHTML=renderChecklistHTML(computed);
  }
  if(typeof _mapPoints!=='undefined' && document.getElementById('map')){
    initTravelMap('map',_mapPoints);
  }
});
"""

def get_all_js():
    """Return combined JS blocks"""
    return REMINDERS_JS + MAP_JS + REVEAL_JS + INIT_JS
