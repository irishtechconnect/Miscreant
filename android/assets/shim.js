(function(){
if(window.__mc)return;window.__mc=1;
var click=HTMLAnchorElement.prototype.click;
function grab(a){
  var name=a.download||a.pathname.split('/').pop();
  fetch(a.href).then(function(r){if(!r.ok)throw 0;return r.blob()}).then(function(b){
    var f=new FileReader();f.onload=function(){Android.save(name,f.result.slice(f.result.indexOf(',')+1))};f.readAsDataURL(b)});
}
HTMLAnchorElement.prototype.click=function(){if(this.download){grab(this);return}return click.call(this)};
document.addEventListener('click',function(e){
  var a=e.target.closest&&e.target.closest('a[download]');
  if(a){e.preventDefault();grab(a)}},true);
if(!window.speechSynthesis){
  window.SpeechSynthesisUtterance=function(t){this.text=t;this.lang='en-IE';this.rate=1;this.pitch=1};
  window.speechSynthesis={speak:function(u){Android.speak(String(u.text),u.rate,u.pitch)},cancel:function(){Android.hush()},getVoices:function(){return[]}};
}
})();
