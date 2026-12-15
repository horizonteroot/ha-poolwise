var t,e,i,o,a,s;const n=globalThis,r=n.ShadowRoot&&(void 0===n.ShadyCSS||n.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,l=Symbol(),d=new WeakMap;let p=class{constructor(t,e,i){if(this._$cssResult$=!0,i!==l)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o;const e=this.t;if(r&&void 0===t){const i=void 0!==e&&1===e.length;i&&(t=d.get(e)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),i&&d.set(e,t))}return t}toString(){return this.cssText}};const c=t=>new p("string"==typeof t?t:t+"",void 0,l),h=(t,...e)=>{const i=1===t.length?t[0]:e.reduce((e,i,o)=>e+(t=>{if(!0===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+t[o+1],t[0]);return new p(i,t,l)},u=r?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const i of t.cssRules)e+=i.cssText;return c(e)})(t):t,{is:g,defineProperty:m,getOwnPropertyDescriptor:_,getOwnPropertyNames:f,getOwnPropertySymbols:v,getPrototypeOf:w}=Object,b=globalThis,x=b.trustedTypes,$=x?x.emptyScript:"",y=b.reactiveElementPolyfillSupport,k=(t,e)=>t,M={toAttribute(t,e){switch(e){case Boolean:t=t?$:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t)}return t},fromAttribute(t,e){let i=t;switch(e){case Boolean:i=null!==t;break;case Number:i=null===t?null:Number(t);break;case Object:case Array:try{i=JSON.parse(t)}catch(t){i=null}}return i}},A=(t,e)=>!g(t,e),S={attribute:!0,type:String,converter:M,reflect:!1,useDefault:!1,hasChanged:A};null!==(t=Symbol.metadata)&&void 0!==t||(Symbol.metadata=Symbol("metadata")),null!==(e=b.litPropertyMetadata)&&void 0!==e||(b.litPropertyMetadata=new WeakMap);let E=class extends HTMLElement{static addInitializer(t){var e;this._$Ei(),(null!==(e=this.l)&&void 0!==e?e:this.l=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=S){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){const i=Symbol(),o=this.getPropertyDescriptor(t,i,e);void 0!==o&&m(this.prototype,t,o)}}static getPropertyDescriptor(t,e,i){var o;const{get:a,set:s}=null!==(o=_(this.prototype,t))&&void 0!==o?o:{get(){return this[e]},set(t){this[e]=t}};return{get:a,set(e){const o=null==a?void 0:a.call(this);null==s||s.call(this,e),this.requestUpdate(t,o,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){var e;return null!==(e=this.elementProperties.get(t))&&void 0!==e?e:S}static _$Ei(){if(this.hasOwnProperty(k("elementProperties")))return;const t=w(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(k("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(k("properties"))){const t=this.properties,e=[...f(t),...v(t)];for(const i of e)this.createProperty(i,t[i])}const t=this[Symbol.metadata];if(null!==t){const e=litPropertyMetadata.get(t);if(void 0!==e)for(const[t,i]of e)this.elementProperties.set(t,i)}this._$Eh=new Map;for(const[t,e]of this.elementProperties){const i=this._$Eu(t,e);void 0!==i&&this._$Eh.set(i,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const e=[];if(Array.isArray(t)){const i=new Set(t.flat(1/0).reverse());for(const t of i)e.unshift(u(t))}else void 0!==t&&e.push(u(t));return e}static _$Eu(t,e){const i=e.attribute;return!1===i?void 0:"string"==typeof i?i:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){var t;this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),null===(t=this.constructor.l)||void 0===t||t.forEach(t=>t(this))}addController(t){var e,i;(null!==(e=this._$EO)&&void 0!==e?e:this._$EO=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&(null===(i=t.hostConnected)||void 0===i||i.call(t))}removeController(t){var e;null===(e=this._$EO)||void 0===e||e.delete(t)}_$E_(){const t=new Map,e=this.constructor.elementProperties;for(const i of e.keys())this.hasOwnProperty(i)&&(t.set(i,this[i]),delete this[i]);t.size>0&&(this._$Ep=t)}createRenderRoot(){var t;const e=null!==(t=this.shadowRoot)&&void 0!==t?t:this.attachShadow(this.constructor.shadowRootOptions);return((t,e)=>{if(r)t.adoptedStyleSheets=e.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const i of e){const e=document.createElement("style"),o=n.litNonce;void 0!==o&&e.setAttribute("nonce",o),e.textContent=i.cssText,t.appendChild(e)}})(e,this.constructor.elementStyles),e}connectedCallback(){var t,e;null!==(t=this.renderRoot)&&void 0!==t||(this.renderRoot=this.createRenderRoot()),this.enableUpdating(!0),null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostConnected)||void 0===e?void 0:e.call(t)})}enableUpdating(t){}disconnectedCallback(){var t;null===(t=this._$EO)||void 0===t||t.forEach(t=>{var e;return null===(e=t.hostDisconnected)||void 0===e?void 0:e.call(t)})}attributeChangedCallback(t,e,i){this._$AK(t,i)}_$ET(t,e){var i;const o=this.constructor.elementProperties.get(t),a=this.constructor._$Eu(t,o);if(void 0!==a&&!0===o.reflect){const s=(void 0!==(null===(i=o.converter)||void 0===i?void 0:i.toAttribute)?o.converter:M).toAttribute(e,o.type);this._$Em=t,null==s?this.removeAttribute(a):this.setAttribute(a,s),this._$Em=null}}_$AK(t,e){var i,o,a;const s=this.constructor,n=s._$Eh.get(t);if(void 0!==n&&this._$Em!==n){const t=s.getPropertyOptions(n),r="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==(null===(i=t.converter)||void 0===i?void 0:i.fromAttribute)?t.converter:M;this._$Em=n;const l=r.fromAttribute(e,t.type);this[n]=null!==(a=null!=l?l:null===(o=this._$Ej)||void 0===o?void 0:o.get(n))&&void 0!==a?a:l,this._$Em=null}}requestUpdate(t,e,i,o=!1,a){var s,n;if(void 0!==t){const r=this.constructor;if(!1===o&&(a=this[t]),null!=i||(i=r.getPropertyOptions(t)),!((null!==(s=i.hasChanged)&&void 0!==s?s:A)(a,e)||i.useDefault&&i.reflect&&a===(null===(n=this._$Ej)||void 0===n?void 0:n.get(t))&&!this.hasAttribute(r._$Eu(t,i))))return;this.C(t,e,i)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(t,e,{useDefault:i,reflect:o,wrapped:a},s){var n,r,l;i&&!(null!==(n=this._$Ej)&&void 0!==n?n:this._$Ej=new Map).has(t)&&(this._$Ej.set(t,null!==(r=null!=s?s:e)&&void 0!==r?r:this[t]),!0!==a||void 0!==s)||(this._$AL.has(t)||(this.hasUpdated||i||(e=void 0),this._$AL.set(t,e)),!0===o&&this._$Em!==t&&(null!==(l=this._$Eq)&&void 0!==l?l:this._$Eq=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){var t,e;if(!this.isUpdatePending)return;if(!this.hasUpdated){if(null!==(t=this.renderRoot)&&void 0!==t||(this.renderRoot=this.createRenderRoot()),this._$Ep){for(const[t,e]of this._$Ep)this[t]=e;this._$Ep=void 0}const e=this.constructor.elementProperties;if(e.size>0)for(const[t,i]of e){const{wrapped:e}=i,o=this[t];!0!==e||this._$AL.has(t)||void 0===o||this.C(t,void 0,i,o)}}let i=!1;const o=this._$AL;try{i=this.shouldUpdate(o),i?(this.willUpdate(o),null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostUpdate)||void 0===e?void 0:e.call(t)}),this.update(o)):this._$EM()}catch(o){throw i=!1,this._$EM(),o}i&&this._$AE(o)}willUpdate(t){}_$AE(t){var e;null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostUpdated)||void 0===e?void 0:e.call(t)}),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&(this._$Eq=this._$Eq.forEach(t=>this._$ET(t,this[t]))),this._$EM()}updated(t){}firstUpdated(t){}};E.elementStyles=[],E.shadowRootOptions={mode:"open"},E[k("elementProperties")]=new Map,E[k("finalized")]=new Map,null==y||y({ReactiveElement:E}),(null!==(i=b.reactiveElementVersions)&&void 0!==i?i:b.reactiveElementVersions=[]).push("2.1.2");const C=globalThis,P=t=>t,z=C.trustedTypes,H=z?z.createPolicy("lit-html",{createHTML:t=>t}):void 0,D="$lit$",L=`lit$${Math.random().toFixed(9).slice(2)}$`,O="?"+L,T=`<${O}>`,N=document,R=()=>N.createComment(""),F=t=>null===t||"object"!=typeof t&&"function"!=typeof t,U=Array.isArray,B="[ \t\n\f\r]",W=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,j=/-->/g,I=/>/g,V=RegExp(`>|${B}(?:([^\\s"'>=/]+)(${B}*=${B}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),q=/'/g,G=/"/g,X=/^(?:script|style|textarea|title)$/i,Z=t=>(e,...i)=>({_$litType$:t,strings:e,values:i}),Y=Z(1),K=Z(2),J=Symbol.for("lit-noChange"),Q=Symbol.for("lit-nothing"),tt=new WeakMap,et=N.createTreeWalker(N,129);function it(t,e){if(!U(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==H?H.createHTML(e):e}const ot=(t,e)=>{const i=t.length-1,o=[];let a,s=2===e?"<svg>":3===e?"<math>":"",n=W;for(let e=0;e<i;e++){const i=t[e];let r,l,d=-1,p=0;for(;p<i.length&&(n.lastIndex=p,l=n.exec(i),null!==l);)p=n.lastIndex,n===W?"!--"===l[1]?n=j:void 0!==l[1]?n=I:void 0!==l[2]?(X.test(l[2])&&(a=RegExp("</"+l[2],"g")),n=V):void 0!==l[3]&&(n=V):n===V?">"===l[0]?(n=null!=a?a:W,d=-1):void 0===l[1]?d=-2:(d=n.lastIndex-l[2].length,r=l[1],n=void 0===l[3]?V:'"'===l[3]?G:q):n===G||n===q?n=V:n===j||n===I?n=W:(n=V,a=void 0);const c=n===V&&t[e+1].startsWith("/>")?" ":"";s+=n===W?i+T:d>=0?(o.push(r),i.slice(0,d)+D+i.slice(d)+L+c):i+L+(-2===d?e:c)}return[it(t,s+(t[i]||"<?>")+(2===e?"</svg>":3===e?"</math>":"")),o]};class at{constructor({strings:t,_$litType$:e},i){let o;this.parts=[];let a=0,s=0;const n=t.length-1,r=this.parts,[l,d]=ot(t,e);if(this.el=at.createElement(l,i),et.currentNode=this.el.content,2===e||3===e){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes)}for(;null!==(o=et.nextNode())&&r.length<n;){if(1===o.nodeType){if(o.hasAttributes())for(const t of o.getAttributeNames())if(t.endsWith(D)){const e=d[s++],i=o.getAttribute(t).split(L),n=/([.?@])?(.*)/.exec(e);r.push({type:1,index:a,name:n[2],strings:i,ctor:"."===n[1]?dt:"?"===n[1]?pt:"@"===n[1]?ct:lt}),o.removeAttribute(t)}else t.startsWith(L)&&(r.push({type:6,index:a}),o.removeAttribute(t));if(X.test(o.tagName)){const t=o.textContent.split(L),e=t.length-1;if(e>0){o.textContent=z?z.emptyScript:"";for(let i=0;i<e;i++)o.append(t[i],R()),et.nextNode(),r.push({type:2,index:++a});o.append(t[e],R())}}}else if(8===o.nodeType)if(o.data===O)r.push({type:2,index:a});else{let t=-1;for(;-1!==(t=o.data.indexOf(L,t+1));)r.push({type:7,index:a}),t+=L.length-1}a++}}static createElement(t,e){const i=N.createElement("template");return i.innerHTML=t,i}}function st(t,e,i=t,o){var a,s,n;if(e===J)return e;let r=void 0!==o?null===(a=i._$Co)||void 0===a?void 0:a[o]:i._$Cl;const l=F(e)?void 0:e._$litDirective$;return(null==r?void 0:r.constructor)!==l&&(null===(s=null==r?void 0:r._$AO)||void 0===s||s.call(r,!1),void 0===l?r=void 0:(r=new l(t),r._$AT(t,i,o)),void 0!==o?(null!==(n=i._$Co)&&void 0!==n?n:i._$Co=[])[o]=r:i._$Cl=r),void 0!==r&&(e=st(t,r._$AS(t,e.values),r,o)),e}class nt{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){var e;const{el:{content:i},parts:o}=this._$AD,a=(null!==(e=null==t?void 0:t.creationScope)&&void 0!==e?e:N).importNode(i,!0);et.currentNode=a;let s=et.nextNode(),n=0,r=0,l=o[0];for(;void 0!==l;){if(n===l.index){let e;2===l.type?e=new rt(s,s.nextSibling,this,t):1===l.type?e=new l.ctor(s,l.name,l.strings,this,t):6===l.type&&(e=new ht(s,this,t)),this._$AV.push(e),l=o[++r]}n!==(null==l?void 0:l.index)&&(s=et.nextNode(),n++)}return et.currentNode=N,a}p(t){let e=0;for(const i of this._$AV)void 0!==i&&(void 0!==i.strings?(i._$AI(t,i,e),e+=i.strings.length-2):i._$AI(t[e])),e++}}class rt{get _$AU(){var t,e;return null!==(e=null===(t=this._$AM)||void 0===t?void 0:t._$AU)&&void 0!==e?e:this._$Cv}constructor(t,e,i,o){var a;this.type=2,this._$AH=Q,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=i,this.options=o,this._$Cv=null===(a=null==o?void 0:o.isConnected)||void 0===a||a}get parentNode(){let t=this._$AA.parentNode;const e=this._$AM;return void 0!==e&&11===(null==t?void 0:t.nodeType)&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=st(this,t,e),F(t)?t===Q||null==t||""===t?(this._$AH!==Q&&this._$AR(),this._$AH=Q):t!==this._$AH&&t!==J&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):(t=>U(t)||"function"==typeof(null==t?void 0:t[Symbol.iterator]))(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==Q&&F(this._$AH)?this._$AA.nextSibling.data=t:this.T(N.createTextNode(t)),this._$AH=t}$(t){var e;const{values:i,_$litType$:o}=t,a="number"==typeof o?this._$AC(t):(void 0===o.el&&(o.el=at.createElement(it(o.h,o.h[0]),this.options)),o);if((null===(e=this._$AH)||void 0===e?void 0:e._$AD)===a)this._$AH.p(i);else{const t=new nt(a,this),e=t.u(this.options);t.p(i),this.T(e),this._$AH=t}}_$AC(t){let e=tt.get(t.strings);return void 0===e&&tt.set(t.strings,e=new at(t)),e}k(t){U(this._$AH)||(this._$AH=[],this._$AR());const e=this._$AH;let i,o=0;for(const a of t)o===e.length?e.push(i=new rt(this.O(R()),this.O(R()),this,this.options)):i=e[o],i._$AI(a),o++;o<e.length&&(this._$AR(i&&i._$AB.nextSibling,o),e.length=o)}_$AR(t=this._$AA.nextSibling,e){var i;for(null===(i=this._$AP)||void 0===i||i.call(this,!1,!0,e);t!==this._$AB;){const e=P(t).nextSibling;P(t).remove(),t=e}}setConnected(t){var e;void 0===this._$AM&&(this._$Cv=t,null===(e=this._$AP)||void 0===e||e.call(this,t))}}class lt{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,i,o,a){this.type=1,this._$AH=Q,this._$AN=void 0,this.element=t,this.name=e,this._$AM=o,this.options=a,i.length>2||""!==i[0]||""!==i[1]?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=Q}_$AI(t,e=this,i,o){const a=this.strings;let s=!1;if(void 0===a)t=st(this,t,e,0),s=!F(t)||t!==this._$AH&&t!==J,s&&(this._$AH=t);else{const o=t;let n,r;for(t=a[0],n=0;n<a.length-1;n++)r=st(this,o[i+n],e,n),r===J&&(r=this._$AH[n]),s||(s=!F(r)||r!==this._$AH[n]),r===Q?t=Q:t!==Q&&(t+=(null!=r?r:"")+a[n+1]),this._$AH[n]=r}s&&!o&&this.j(t)}j(t){t===Q?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,null!=t?t:"")}}class dt extends lt{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===Q?void 0:t}}class pt extends lt{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==Q)}}class ct extends lt{constructor(t,e,i,o,a){super(t,e,i,o,a),this.type=5}_$AI(t,e=this){var i;if((t=null!==(i=st(this,t,e,0))&&void 0!==i?i:Q)===J)return;const o=this._$AH,a=t===Q&&o!==Q||t.capture!==o.capture||t.once!==o.once||t.passive!==o.passive,s=t!==Q&&(o===Q||a);a&&this.element.removeEventListener(this.name,this,o),s&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){var e,i;"function"==typeof this._$AH?this._$AH.call(null!==(i=null===(e=this.options)||void 0===e?void 0:e.host)&&void 0!==i?i:this.element,t):this._$AH.handleEvent(t)}}class ht{constructor(t,e,i){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(t){st(this,t)}}const ut=C.litHtmlPolyfillSupport;null==ut||ut(at,rt),(null!==(o=C.litHtmlVersions)&&void 0!==o?o:C.litHtmlVersions=[]).push("3.3.3");const gt=globalThis;class mt extends E{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){var t,e;const i=super.createRenderRoot();return null!==(t=(e=this.renderOptions).renderBefore)&&void 0!==t||(e.renderBefore=i.firstChild),i}update(t){const e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=((t,e,i)=>{var o,a;const s=null!==(o=null==i?void 0:i.renderBefore)&&void 0!==o?o:e;let n=s._$litPart$;if(void 0===n){const t=null!==(a=null==i?void 0:i.renderBefore)&&void 0!==a?a:null;s._$litPart$=n=new rt(e.insertBefore(R(),t),t,void 0,null!=i?i:{})}return n._$AI(t),n})(e,this.renderRoot,this.renderOptions)}connectedCallback(){var t;super.connectedCallback(),null===(t=this._$Do)||void 0===t||t.setConnected(!0)}disconnectedCallback(){var t;super.disconnectedCallback(),null===(t=this._$Do)||void 0===t||t.setConnected(!1)}render(){return J}}mt._$litElement$=!0,mt.finalized=!0,null===(a=gt.litElementHydrateSupport)||void 0===a||a.call(gt,{LitElement:mt});const _t=gt.litElementPolyfillSupport;null==_t||_t({LitElement:mt}),(null!==(s=gt.litElementVersions)&&void 0!==s?s:gt.litElementVersions=[]).push("4.2.2");const ft=new Set(["unknown","unavailable","","none"]);function vt(t,e,i,o){const a={type:"poolwise/doses",start:i.toISOString(),end:o.toISOString()};return e&&(a.entry_id=e),t.callWS(a).then(t=>Array.isArray(t)?t:[])}function wt(t,e){if(!t||!e)return;const i=t.states[e];return i&&!ft.has(i.state)?i:void 0}function bt(t,e){const i=wt(t,e);if(!i)return null;const o=Number(i.state);return Number.isFinite(o)?o:null}function xt(t,e){const i=wt(t,e);return i?"on"===i.state||"off"!==i.state&&null:null}async function $t(t,e,i,o){const a=e.filter(Boolean);if(!a.length)return{};return await t.callWS({type:"history/history_during_period",start_time:i.toISOString(),end_time:o.toISOString(),entity_ids:a,minimal_response:!0,no_attributes:!0,significant_changes_only:!1})||{}}function yt(t){const e=[];for(const i of t||[]){if(ft.has(i.s))continue;const t=Number(i.s);Number.isFinite(t)&&e.push({t:1e3*i.lu,v:t})}return e}function kt(t,e,i=t=>"on"===t){const o=[];let a=null;for(const e of t||[]){const t=1e3*e.lu,s=i(e.s);s&&null===a&&(a=t),s||null===a||(o.push({start:a,end:t}),a=null)}return null!==a&&o.push({start:a,end:e}),o}function Mt(t,e,i=240){if(t.length<=i)return t;const o=(e.end-e.start)/i,a=[];let s=0;for(let n=0;n<i;n++){const i=e.start+(n+1)*o;let r=0,l=0,d=1/0,p=-1/0;for(;s<t.length&&t[s].t<i;){const e=t[s].v;r+=e,l++,e<d&&(d=e),e>p&&(p=e),s++}l&&a.push({t:i-o/2,v:r/l,lo:d,hi:p})}return a}async function At(t,e,i,o,a,s){const n=e.filter(Boolean);if(!n.length)return{};return await t.callWS({type:"recorder/statistics_during_period",start_time:i.toISOString(),end_time:o.toISOString(),statistic_ids:n,period:a,types:s})||{}}function St(t){const e=[];for(const i of t||[])null!==i.change&&void 0!==i.change&&e.push({t:i.start,v:Math.max(i.change,0)});return e}function Et(t,e){let i=null;for(const o of t){if(o.t>e)break;i=o}return i}function Ct(t,e){let i=null,o=1/0;for(const a of t){const t=Math.abs(a.t-e);t<o&&(o=t,i=a)}return i}function Pt(t,e){if(!t)return e;const[i,o,a]=t.split(":").map(Number);return Number.isFinite(i)?i+(o||0)/60+(a||0)/3600:e}const zt={loading:"Loading PoolWise…",error:"PoolWise is not available",error_hint:"Check that the integration is set up and loaded.",water:"Water",air:"Air",stale:"old reading",no_flow:"no flow",not_validated:"not validated",valid_in:"valid in {minutes} min",ago_hours:"{hours} h ago",ago_days:"{days} d ago",render_error:"PoolWise could not draw this card",pump_on:"Pump running",pump_off:"Pump stopped",pump_unknown:"Pump unknown",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancel boost",boost_left:"{time} left",urgency:"Urgent",interlock:"Dosing without flow",ph:"pH",orp:"ORP",setpoint:"setpoint",filtration:"Filtration today",done:"Done",solar:"Solar",grid:"Grid",pending:"Pending",deadline:"Deadline",hours_of:"{done} of {target} h",hours_max:"max {max} h",acid:"Acid",chlorine:"Chlorine",days_left:"{days} d left",low:"low",empty:"empty",blocked:"blocked",probes:"Probes",probe_ph:"pH probe",probe_orp:"ORP probe",confidence_high:"High confidence",confidence_medium:"Medium confidence",confidence_low:"Low confidence",recalibrate_in:"recalibrate in {days} d",recalibrate_overdue:"recalibration {days} d overdue",life_left:"{percent} % life",model:"Model",model_learning:"Learning",temperature:"Temperature",consumption:"Product dosed",filtration_hours:"Filtration hours per day",dose:"dose",average:"average",pump_running_band:"pump running",ideal_band:"ideal band",no_data:"No data in this range",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 year",charts_title:"Pool charts",ed_entry:"PoolWise entry",ed_title:"Title",ed_theme:"Style",ed_theme_glass:"Dark glass",ed_theme_auto:"Follow the Home Assistant theme",ed_language:"Language",ed_language_auto:"Automatic (your profile, then the server)",ed_language_es:"Spanish",ed_language_en:"English",ed_range:"Default range",ed_show_pool:"Pool",ed_show_gauges:"pH and ORP gauges",ed_show_sparklines:"24 h mini charts",ed_show_timeline:"Filtration plan",ed_show_bottles:"Bottles",ed_show_probes:"Probes",ed_show_explanation:"What it is doing and why",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperature",ed_show_consumption:"Product dosed",ed_show_filtration:"Filtration hours",ed_sections:"Sections",ed_only_entry:"(the only pool)",uv:"UV",dose_progress:"{product} {done}/{target} mL",dose_volume:"{product} {done} mL",dose_minutes:"{minutes} min",dose_last:"Last dose: {product} {volume} · {time}",dose_no_flow:"Dosing without flow",dose_origin:"Origin",dose_started:"Started",dose_ended:"Ended",dose_mode:"Mode",origin_poolwise_auto:"PoolWise automatic",origin_poolwise_manual:"PoolWise manual",origin_external:"External",origin_manual_log:"Poured by hand",mode_off:"Off",mode_shadow:"Shadow",mode_auto:"Automatic",suggest_add:"Add ~{amount} of {product}",suggest_half:"half now: {amount}",suggest_none:"No {product} needed",log_dose:"Log dose",log_confirm:"Save",log_cancel:"Cancel",log_volume:"Amount poured",alarm:"Alarm",ed_dosing_animation:"Dose animations",ed_anim_off:"Off (progress and texts only)",ed_anim_simple:"Simple (bubbles)",ed_anim_full:"Full (dosers, drops and bubbles)",ed_force_animation:"Keep this level on slow devices",log_failed:"The dose could not be logged",ed_show_weather:"Weather line"},Ht={loading:"Cargando PoolWise…",error:"PoolWise no está disponible",error_hint:"Comprueba que la integración está configurada y cargada.",water:"Agua",air:"Aire",stale:"lectura antigua",no_flow:"sin caudal",not_validated:"sin validar",valid_in:"válido en {minutes} min",ago_hours:"hace {hours} h",ago_days:"hace {days} d",render_error:"PoolWise no ha podido dibujar esta tarjeta",pump_on:"Bomba en marcha",pump_off:"Bomba parada",pump_unknown:"Bomba desconocida",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancelar Boost",boost_left:"quedan {time}",urgency:"Urgente",interlock:"Dosificación sin caudal",ph:"pH",orp:"ORP",setpoint:"consigna",filtration:"Filtrado de hoy",done:"Hecho",solar:"Solar",grid:"Red",pending:"Pendiente",deadline:"Hora límite",hours_of:"{done} de {target} h",hours_max:"máx. {max} h",acid:"Ácido",chlorine:"Cloro",days_left:"{days} d restantes",low:"baja",empty:"vacía",blocked:"bloqueado",probes:"Sondas",probe_ph:"Sonda de pH",probe_orp:"Sonda de ORP",confidence_high:"Confianza alta",confidence_medium:"Confianza media",confidence_low:"Confianza baja",recalibrate_in:"recalibrar en {days} d",recalibrate_overdue:"recalibración atrasada {days} d",life_left:"{percent} % de vida",model:"Modelo",model_learning:"Aprendiendo",temperature:"Temperatura",consumption:"Producto dosificado",filtration_hours:"Horas de filtrado por día",dose:"dosis",average:"media",pump_running_band:"bomba en marcha",ideal_band:"banda ideal",no_data:"Sin datos en este rango",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 año",charts_title:"Gráficas de la piscina",ed_entry:"Entrada de PoolWise",ed_title:"Título",ed_theme:"Estilo",ed_theme_glass:"Cristal oscuro",ed_theme_auto:"Seguir el tema de Home Assistant",ed_language:"Idioma",ed_language_auto:"Automático (tu perfil y, si no, el servidor)",ed_language_es:"Español",ed_language_en:"Inglés",ed_range:"Rango por defecto",ed_show_pool:"Piscina",ed_show_gauges:"Indicadores de pH y ORP",ed_show_sparklines:"Minigráficas de 24 h",ed_show_timeline:"Plan de filtrado",ed_show_bottles:"Garrafas",ed_show_probes:"Sondas",ed_show_explanation:"Qué está haciendo y por qué",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperatura",ed_show_consumption:"Producto dosificado",ed_show_filtration:"Horas de filtrado",ed_sections:"Secciones",ed_only_entry:"(la única piscina)",uv:"UV",dose_progress:"{product} {done}/{target} mL",dose_volume:"{product} {done} mL",dose_minutes:"{minutes} min",dose_last:"Última dosis: {product} {volume} · {time}",dose_no_flow:"Dosificando sin caudal",dose_origin:"Origen",dose_started:"Inicio",dose_ended:"Fin",dose_mode:"Modo",origin_poolwise_auto:"PoolWise automático",origin_poolwise_manual:"PoolWise manual",origin_external:"Externa",origin_manual_log:"Echada a mano",mode_off:"Apagado",mode_shadow:"Sombra",mode_auto:"Automático",suggest_add:"Echa ~{amount} de {product}",suggest_half:"la mitad ahora: {amount}",suggest_none:"No hace falta {product}",log_dose:"Apuntar dosis",log_confirm:"Guardar",log_cancel:"Cancelar",log_volume:"Cantidad echada",alarm:"Alarma",ed_dosing_animation:"Animaciones de dosis",ed_anim_off:"Desactivadas (solo progreso y textos)",ed_anim_simple:"Simple (burbujas)",ed_anim_full:"Completa (dosificadores, gotas y burbujas)",ed_force_animation:"Mantener este nivel en dispositivos lentos",log_failed:"No se ha podido apuntar la dosis",ed_show_weather:"Línea del tiempo meteorológico"},Dt={en:{boost:"Boost",running:"Filtering",pending:"Hours pending",guaranteed_done:"Guaranteed hours done",done:"Done for today"},es:{boost:"Boost",running:"Filtrando",pending:"Horas pendientes",guaranteed_done:"Horas garantizadas hechas",done:"Hecho por hoy"}},Lt={en:{off:"Off",management_off:"Automatic management off",not_configured:"Dose actions not set",pump_off:"Waiting for the pump",waiting_flow:"Waiting for flow",no_reading:"No reading",stale_reading:"Reading too old",out_of_range:"Reading not credible",verifying:"Probe being checked",dosing:"Dosing",mixing:"Mixing",blocked:"Blocked",in_range:"Fine",cannot_correct:"Cannot correct",ph_first:"pH goes first",ph_too_high:"pH too high",low_confidence:"Probe not trusted",bottle_empty:"Bottle empty",waiting_other:"Pause between products",daily_limit:"Daily limit reached",would_dose:"Would dose (shadow)",dose_requested:"Dose requested",retry_wait:"Waiting to retry"},es:{off:"Apagado",management_off:"Gestión automática apagada",not_configured:"Acciones de dosis sin configurar",pump_off:"Esperando a la bomba",waiting_flow:"Esperando caudal",no_reading:"Sin lectura",stale_reading:"Lectura antigua",out_of_range:"Lectura no creíble",verifying:"Verificando la sonda",dosing:"Dosificando",mixing:"Mezclando",blocked:"Bloqueado",in_range:"Correcto",cannot_correct:"No puede corregir",ph_first:"Primero el pH",ph_too_high:"pH demasiado alto",low_confidence:"Sonda no fiable",bottle_empty:"Garrafa vacía",waiting_other:"Pausa entre productos",daily_limit:"Tope diario alcanzado",would_dose:"Dosificaría (sombra)",dose_requested:"Dosis pedida",retry_wait:"Esperando para reintentar"}};function Ot(t){const e=(t||"").toLowerCase();return e.startsWith("es")||e.startsWith("en")}function Tt(t){return t.toLowerCase().startsWith("es")}function Nt(t){var e;return(null===(e=null==t?void 0:t.locale)||void 0===e?void 0:e.language)||(null==t?void 0:t.language)||void 0}function Rt(t,e){var i;if("es"===e||"en"===e)return e;const o=Nt(t);if(Ot(o))return o;const a=null===(i=null==t?void 0:t.config)||void 0===i?void 0:i.language;return Ot(a)?a:"en"}function Ft(t,e,i={}){var o,a;let s=null!==(a=null!==(o=(Tt(t)?Ht:zt)[e])&&void 0!==o?o:zt[e])&&void 0!==a?a:e;for(const[t,e]of Object.entries(i))s=s.replace(`{${t}}`,String(e));return s}function Ut(t,e,i=1){if(null==e||!Number.isFinite(e))return"—";const o=e.toFixed(i);return Tt(t)?o.replace(".",","):o}const Bt="undefined"!=typeof CSS&&"function"==typeof CSS.supports&&CSS.supports("container-type","inline-size");let Wt;class jt extends mt{constructor(){super(...arguments),this._failed=!1,this._loading=!1,this._retryAt=0}get _lang(){var t;return Rt(this.hass,null===(t=this._config)||void 0===t?void 0:t.language)}connectedCallback(){super.connectedCallback(),function(){if(void 0===Wt){if(!document.body)return!0;const t=document.createElement("div");t.style.cssText="display:flex;flex-direction:column;row-gap:1px;position:absolute;visibility:hidden",t.appendChild(document.createElement("div")),t.appendChild(document.createElement("div")),document.body.appendChild(t),Wt=1===t.scrollHeight,document.body.removeChild(t)}return Wt}()||this.classList.add("pw-no-gap"),Bt||!("ResizeObserver"in window)||this._sizer||(this._sizer=new ResizeObserver(t=>{const e=t[0].contentRect.width;e&&(this.classList.toggle("pw-wide",e>=this.breakpoints.wide),this.classList.toggle("pw-narrow",e<=this.breakpoints.narrow))}),this._sizer.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._sizer&&(this._sizer.disconnect(),this._sizer=void 0)}render(){try{const t=this.renderCard();return this._lastError=void 0,t}catch(t){const e=t instanceof Error?t.message:String(t);return e!==this._lastError&&(this._lastError=e,console.error("PoolWise: the card could not be drawn",t)),Y`<ha-card>
        <div class="message">
          <b>${Ft(this._lang,"render_error")}</b>
          <code>${e}</code>
        </div>
      </ha-card>`}}languageChanged(t){var e;const i=null===(e=this._config)||void 0===e?void 0:e.language;return Rt(t,i)!==Rt(this.hass,i)||Nt(t)!==Nt(this.hass)}extraEntities(){return[]}poolReady(){}willUpdate(t){var e;if(t.has("_config")){const t="auto"===(null===(e=this._config)||void 0===e?void 0:e.theme)?"auto":"glass";this.getAttribute("theme")!==t&&this.setAttribute("theme",t)}this._maybeLoad()}syncDark(){var t,e;const i=!0===(null===(e=null===(t=this.hass)||void 0===t?void 0:t.themes)||void 0===e?void 0:e.darkMode);this.hasAttribute("dark")!==i&&this.toggleAttribute("dark",i)}shouldUpdate(t){if(this.syncDark(),t.size>1||!t.has("hass"))return!0;const e=t.get("hass");if(!e||!this.hass||!this._pool)return!0;if(this.languageChanged(e))return!0;const i=[...Object.values(this._pool.entities),...Object.values(this._pool.sources),...this.extraEntities()];for(const t of i)if(t&&e.states[t]!==this.hass.states[t])return!0;return!1}_maybeLoad(){if(!this.hass||!this._config||this._loading)return;const t=this._config.entry_id||null;this._pool&&this._loadedEntry===t||this._failed&&this._loadedEntry===t&&Date.now()<this._retryAt||(this._loading=!0,this._loadedEntry=t,function(t,e){const i={type:"poolwise/config"};return e&&(i.entry_id=e),t.callWS(i)}(this.hass,t||void 0).then(t=>{this._pool=t,this._failed=!1,this.poolReady()}).catch(()=>{this._pool=void 0,this._failed=!0,this._retryAt=Date.now()+3e4,window.setTimeout(()=>this.requestUpdate(),30100)}).finally(()=>{this._loading=!1}))}eid(t){var e;return null===(e=this._pool)||void 0===e?void 0:e.entities[t]}entity(t){return wt(this.hass,this.eid(t))}value(t){return bt(this.hass,this.eid(t))}on(t){return xt(this.hass,this.eid(t))}stateText(t){var e,i,o,a;const s=this.entity(t);if(!s)return null;const n=function(t,e,i){const o=Tt(t)?"es":"en";return"filtration_status"===e?Dt[o][i]:"acid_status"===e||"chlorine_status"===e?Lt[o][i]:void 0}(this._lang,t,s.state);if(n&&!function(t,e){return!(!t||!e)&&t.toLowerCase().split("-")[0]===e.toLowerCase().split("-")[0]}(this._lang,Nt(this.hass)))return n;try{return null!==(a=null!==(o=null===(i=null===(e=this.hass)||void 0===e?void 0:e.formatEntityState)||void 0===i?void 0:i.call(e,s))&&void 0!==o?o:n)&&void 0!==a?a:s.state}catch{return null!=n?n:s.state}}}function It(t,e,i){const o=i.map(([t,e])=>`${t}{${e}}`).join(""),a=i.map(([t,i])=>`${(t=>t.split(",").map(t=>`:host(.${e}) ${t.trim()}`).join(","))(t)}{${i}}`).join("");return c(`@container ${t}{${o}}${a}`)}function Vt(t){return c(t.map(([t,e,i])=>`:host(.pw-no-gap) ${t}{margin-${e}:${i}px}`).join(""))}jt.properties={hass:{attribute:!1},_config:{state:!0},_pool:{state:!0},_failed:{state:!0}};const qt=h`
  :host {
    display: block;
    container-type: inline-size;
    --pw-bg: linear-gradient(
      150deg,
      rgba(16, 34, 54, 0.78) 0%,
      rgba(8, 20, 36, 0.7) 55%,
      rgba(6, 26, 40, 0.74) 100%
    );
    --pw-border: rgba(94, 234, 255, 0.28);
    --pw-shadow:
      0 0 0 1px rgba(94, 234, 255, 0.05), 0 10px 40px rgba(0, 0, 0, 0.35),
      0 0 34px rgba(0, 229, 255, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    --pw-blur: blur(18px) saturate(140%);
    --pw-text: #eaf7ff;
    --pw-muted: rgba(226, 243, 255, 0.62);
    --pw-faint: rgba(226, 243, 255, 0.14);
    --pw-panel: rgba(255, 255, 255, 0.045);
    --pw-panel-border: rgba(255, 255, 255, 0.07);
    --pw-accent: #5eeaff;
    --pw-ok: #4ade80;
    --pw-warn: #fbbf24;
    --pw-bad: #fb7185;
    --pw-solar: #fbbf24;
    --pw-grid: #a78bfa;
    /* Product colours: red for pH and acid, yellow for ORP and chlorine. A
       theme can set --poolwise-ph-color and --poolwise-chlorine-color. The
       "-text" tones are the ones used for text and thin lines. */
    --pw-acid: var(--poolwise-ph-color, #f87171);
    --pw-chlorine: var(--poolwise-chlorine-color, #facc15);
    --pw-acid-text: var(--pw-acid);
    --pw-chlorine-text: var(--pw-chlorine);
    /* Over the water, which is always dark, whatever the theme. */
    --pw-acid-bright: var(--poolwise-ph-color, #f87171);
    --pw-chlorine-bright: var(--poolwise-chlorine-color, #facc15);
    --pw-air: #c4b5fd;
    --pw-radius: 22px;
    /* Tints of the colours above. Fixed values here, for the browsers
       without color-mix(); the real mixes are set further down. */
    --pw-ok-40: rgba(74, 222, 128, 0.4);
    --pw-ok-70: rgba(74, 222, 128, 0.7);
    --pw-accent-4: rgba(94, 234, 255, 0.04);
    --pw-accent-12: rgba(94, 234, 255, 0.12);
    --pw-accent-25: rgba(94, 234, 255, 0.25);
    --pw-accent-40: rgba(94, 234, 255, 0.4);
    --pw-accent-50: rgba(94, 234, 255, 0.5);
    --pw-accent-60: rgba(94, 234, 255, 0.6);
    --pw-warn-45: rgba(251, 191, 36, 0.45);
    --pw-bad-12: rgba(251, 113, 133, 0.12);
    --pw-bad-50: rgba(251, 113, 133, 0.5);
    --pw-acid-bubble: rgb(252, 196, 196);
    --pw-chlorine-bubble: rgb(253, 236, 160);
  }
  :host([theme="auto"]) {
    --pw-bg: var(--ha-card-background, var(--card-background-color, #fff));
    --pw-border: var(--ha-card-border-color, var(--divider-color, #e0e0e0));
    --pw-shadow: var(--ha-card-box-shadow, none);
    --pw-blur: none;
    --pw-text: var(--primary-text-color, #1c1c1c);
    --pw-muted: var(--secondary-text-color, #6b7280);
    --pw-faint: var(--divider-color, rgba(0, 0, 0, 0.12));
    --pw-panel: rgba(127, 127, 127, 0.08);
    --pw-panel-border: rgba(127, 127, 127, 0.14);
    --pw-accent: var(--primary-color, #03a9f4);
    --pw-ok: var(--success-color, #2e9e5b);
    --pw-warn: var(--warning-color, #e59a00);
    --pw-bad: var(--error-color, #db4437);
    --pw-solar: #e8a400;
    --pw-grid: #7c5cd6;
    /* On a light background the yellow is too pale for text: it gets a
       darker tone, and so does the red. */
    --pw-acid: var(--poolwise-ph-color, #e53935);
    --pw-chlorine: var(--poolwise-chlorine-color, #e0aa00);
    --pw-acid-text: var(--poolwise-ph-color, #c62828);
    --pw-chlorine-text: var(--poolwise-chlorine-color, #8a6a00);
    --pw-air: #8e6bd8;
    --pw-radius: var(--ha-card-border-radius, 12px);
    /* The theme colours are not known here: lines fall back to the plain
       colour, fills to the panel tint and glows to nothing. */
    --pw-ok-40: var(--pw-ok);
    --pw-ok-70: transparent;
    --pw-accent-4: var(--pw-panel);
    --pw-accent-12: var(--pw-panel);
    --pw-accent-25: var(--pw-accent);
    --pw-accent-40: var(--pw-accent);
    --pw-accent-50: transparent;
    --pw-accent-60: transparent;
    --pw-warn-45: var(--pw-warn);
    --pw-bad-12: var(--pw-panel);
    --pw-bad-50: var(--pw-bad);
  }
  /* The Home Assistant theme is dark: the bright tones read well as text. */
  :host([theme="auto"][dark]) {
    --pw-acid: var(--poolwise-ph-color, #f87171);
    --pw-chlorine: var(--poolwise-chlorine-color, #facc15);
    --pw-acid-text: var(--pw-acid);
    --pw-chlorine-text: var(--pw-chlorine);
    --pw-air: #c4b5fd;
  }
  @supports (color: color-mix(in srgb, red 50%, blue)) {
    :host,
    :host([theme="auto"]) {
      --pw-ok-40: color-mix(in srgb, var(--pw-ok) 40%, transparent);
      --pw-ok-70: color-mix(in srgb, var(--pw-ok) 70%, transparent);
      --pw-accent-4: color-mix(in srgb, var(--pw-accent) 4%, transparent);
      --pw-accent-12: color-mix(in srgb, var(--pw-accent) 12%, transparent);
      --pw-accent-25: color-mix(in srgb, var(--pw-accent) 25%, transparent);
      --pw-accent-40: color-mix(in srgb, var(--pw-accent) 40%, transparent);
      --pw-accent-50: color-mix(in srgb, var(--pw-accent) 50%, transparent);
      --pw-accent-60: color-mix(in srgb, var(--pw-accent) 60%, transparent);
      --pw-warn-45: color-mix(in srgb, var(--pw-warn) 45%, transparent);
      --pw-bad-12: color-mix(in srgb, var(--pw-bad) 12%, transparent);
      --pw-bad-50: color-mix(in srgb, var(--pw-bad) 50%, transparent);
      --pw-acid-bubble: color-mix(in srgb, var(--pw-acid-bright) 45%, #fff);
      --pw-chlorine-bubble: color-mix(in srgb, var(--pw-chlorine-bright) 40%, #fff);
    }
    /* Whatever colour the theme sets, its text tone is darkened on light. */
    :host([theme="auto"]:not([dark])) {
      --pw-acid-text: color-mix(in srgb, var(--pw-acid) 68%, #000);
      --pw-chlorine-text: color-mix(in srgb, var(--pw-chlorine) 55%, #000);
    }
  }
  /* Without the blur behind the card, the glass needs to be more opaque. */
  @supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
    :host(:not([theme="auto"])) {
      --pw-bg: linear-gradient(
        150deg,
        rgba(16, 34, 54, 0.95) 0%,
        rgba(8, 20, 36, 0.93) 55%,
        rgba(6, 26, 40, 0.94) 100%
      );
    }
  }
  ha-card {
    display: block;
    position: relative;
    overflow: hidden;
    box-sizing: border-box;
    height: 100%;
    padding: 16px;
    color: var(--pw-text);
    background: var(--pw-bg);
    border: 1px solid var(--pw-border);
    border-radius: var(--pw-radius);
    box-shadow: var(--pw-shadow);
    -webkit-backdrop-filter: var(--pw-blur);
    backdrop-filter: var(--pw-blur);
    font-family: var(
      --paper-font-body1_-_font-family,
      var(--ha-font-family-body, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif)
    );
  }
  .panel {
    background: var(--pw-panel);
    border: 1px solid var(--pw-panel-border);
    border-radius: 16px;
    padding: 12px;
    min-width: 0;
  }
  .label {
    font-size: 11px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--pw-muted);
    font-weight: 600;
  }
  .muted {
    color: var(--pw-muted);
  }
  .header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
    min-width: 0;
  }
  .title {
    font-size: 18px;
    font-weight: 650;
    letter-spacing: 0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    flex: 1 1 auto;
    min-width: 0;
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    background: var(--pw-panel);
    border: 1px solid var(--pw-panel-border);
    color: var(--pw-text);
  }
  .chip.ok {
    color: var(--pw-ok);
    border-color: var(--pw-ok-40);
  }
  .chip.accent {
    color: var(--pw-accent);
    border-color: var(--pw-accent-40);
  }
  .chip.warn {
    color: var(--pw-warn);
    border-color: var(--pw-warn-45);
  }
  .chip.bad {
    color: var(--pw-bad);
    border-color: var(--pw-bad-50);
    background: var(--pw-bad-12);
  }
  /* An alarm is never told by colour alone (red is also the colour of the
     pH): it carries this icon, which blinks. */
  .alarm-icon {
    width: 14px;
    height: 14px;
    flex: none;
    fill: currentColor;
    animation: pw-blink 1.2s steps(2, start) infinite;
  }
  @keyframes pw-blink {
    to {
      opacity: 0.35;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .alarm-icon {
      animation: none;
    }
  }
  .dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: currentColor;
    box-shadow: 0 0 8px currentColor;
    flex: none;
  }
  .message {
    padding: 28px 12px;
    text-align: center;
    color: var(--pw-muted);
  }
  .message b {
    display: block;
    color: var(--pw-text);
    margin-bottom: 4px;
  }
  .message code {
    display: block;
    margin-top: 8px;
    font-size: 12px;
    white-space: pre-wrap;
    word-break: break-word;
    color: var(--pw-bad);
  }
  ${Vt([[".header > * + *","left",8],[".chip > .dot","right",6],[".chip > svg","right",6]])}
`,Gt=36e5,Xt=864e5,Zt=3e5,Yt=["24h","7d","30d","1y"],Kt={"24h":{length:Xt,lines:null,history:!0,doses:"hour",bars:"hour",barMs:Gt,filtration:"day",filtrationLength:7*Xt},"7d":{length:7*Xt,lines:"5minute",history:!0,doses:"hour",bars:"day",barMs:Xt,filtration:"day",filtrationLength:7*Xt},"30d":{length:30*Xt,lines:"hour",history:!1,doses:"hour",bars:"day",barMs:Xt,filtration:"day",filtrationLength:30*Xt},"1y":{length:365*Xt,lines:"day",history:!1,doses:"day",bars:"week",barMs:7*Xt,filtration:"week",filtrationLength:365*Xt}};function Jt(t,e,i=4){var o;const a=(e-t||1)/i,s=10**Math.floor(Math.log10(a)),n=null!==(o=[1,2,2.5,5,10].map(t=>t*s).find(t=>t>=a))&&void 0!==o?o:a,r=[];for(let i=Math.ceil(t/n)*n;i<=e+1e-6*n;i+=n)r.push(Number(i.toFixed(6)));return r}function Qt(t){const e=t.length>1?Math.abs(t[1]-t[0]):1;return e>=1?0:e>=.1?1:2}class te extends jt{constructor(){super(...arguments),this._range="24h",this._hover=null,this._width=0,this._busy=!1,this._loadedAt=0,this._request=0,this.breakpoints={wide:560,narrow:559}}static getConfigElement(){return document.createElement("poolwise-chart-card-editor")}static getStubConfig(){return{theme:"glass",range:"24h"}}setConfig(t){var e;if(!t)throw new Error("Invalid configuration");const i=null===(e=this._config)||void 0===e?void 0:e.range;this._config={...t},t.range&&t.range!==i&&Yt.includes(t.range)&&(this._range=t.range,this._loadedAt=0)}getCardSize(){return 12}getGridOptions(){return{columns:12,min_columns:6,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>this._load(),6e4),this._resize=new ResizeObserver(t=>{const e=Math.floor(t[0].contentRect.width);e&&Math.abs(e-this._width)>4&&(this._width=e)}),this._resize.observe(this)}disconnectedCallback(){var t;super.disconnectedCallback(),window.clearInterval(this._timer),null===(t=this._resize)||void 0===t||t.disconnect()}poolReady(){this._loadedAt=0,this._load()}extraEntities(){return[]}shouldUpdate(t){return this.syncDark(),1!==t.size||!t.has("hass")||!this._pool||this.languageChanged(t.get("hass"))}_show(t){var e;return!1!==(null===(e=this._config)||void 0===e?void 0:e[t])}_setRange(t){t!==this._range&&(this._range=t,this._hover=null,this._loadedAt=0,this._load())}async _load(){const t=this.hass,e=this._pool;if(!t||!e)return;const i=Date.now();if(i-this._loadedAt<Zt)return;this._loadedAt=i;const o=++this._request,a=this._range,s=Kt[a],n={start:i-s.length,end:i},r=new Date(n.start),l=new Date(i),d=e.entities,p=e.sources.air_temperature||"",c=[d.ph,d.orp,d.water_temperature,p].filter(Boolean);this._busy=!0;try{const h=s.history?[d.pump_running,d.acid_dosed_today,d.chlorine_dosed_today,...s.lines?[]:c]:[],u=new Date(i);u.setHours(24,0,0,0);const g="hour"===s.bars?Math.ceil(i/Gt)*Gt:u.getTime(),m={start:g-s.length,end:g},_={start:u.getTime()-s.filtrationLength,end:u.getTime()},[f,v,w,b,x,$]=await Promise.all([h.length?$t(t,h,r,l):Promise.resolve({}),s.lines?At(t,c,r,l,s.lines,["mean","min","max"]):Promise.resolve({}),s.history?Promise.resolve({}):At(t,[d.acid_consumed,d.chlorine_consumed],r,l,s.doses,["change"]),At(t,[d.acid_consumed,d.chlorine_consumed],new Date(m.start),l,s.bars,["change"]),At(t,[d.filtered_hours_today],new Date(_.start),l,s.filtration,["change","max"]),vt(t,e.entry_id,r,l).catch(()=>null)]);if(o!==this._request)return;const y=f,k=t=>t?s.lines?function(t){var e,i;const o=[];for(const a of t||[])null!==a.mean&&void 0!==a.mean&&o.push({t:(a.start+a.end)/2,v:a.mean,lo:null!==(e=a.min)&&void 0!==e?e:void 0,hi:null!==(i=a.max)&&void 0!==i?i:void 0});return o}(v[t]):Mt(yt(y[t]),n,288):[],M=(t,e,i)=>{if($)return function(t,e,i){const o=[];for(const a of t){const t=Date.parse(null==a?void 0:a.started_at),s=Number(null==a?void 0:a.volume_ml);(null==a?void 0:a.product)===e&&Number.isFinite(t)&&Number.isFinite(s)&&(t<i.start||t>i.end||s<=0||o.push({t,v:s,logged:!0,origin:a.origin,response:a.response,target:a.target_ml}))}return o.sort((t,e)=>t.t-e.t)}($,t,n);const o=s.history?function(t,e=1){const i=[];for(let o=1;o<t.length;o++){const a=t[o].v-t[o-1].v;if(a>=e){const e=i[i.length-1];e&&t[o].t-e.t<6e5?e.v+=a:i.push({t:t[o].t,v:a})}}return i}(yt(y[e])):St(w[i]).filter(t=>t.v>=1);return o.map(t=>({...t,logged:!1}))},A="week"===s.filtration?7:1;this._data={range:a,span:n,ph:k(d.ph),orp:k(d.orp),water:k(d.water_temperature),air:k(p),pump:s.history?kt(y[d.pump_running],i):[],acidDoses:M("acid",d.acid_dosed_today,d.acid_consumed),chlorineDoses:M("chlorine",d.chlorine_dosed_today,d.chlorine_consumed),acidUse:St(b[d.acid_consumed]),chlorineUse:St(b[d.chlorine_consumed]),filtration:(x[d.filtered_hours_today]||[]).map(t=>{var e,i;const o=1===A?null!==(e=t.max)&&void 0!==e?e:t.change:null!==(i=t.change)&&void 0!==i?i:7*t.max;return{t:t.start,v:Math.max(Number(o)||0,0)/A}}),filtrationSpan:_,barSpan:m}}catch{o===this._request&&(this._loadedAt=i-Zt+3e4)}finally{o===this._request&&(this._busy=!1)}}renderCard(){if(!this._config||!this.hass)return Y``;const t=this._lang;if(!this._pool)return Y`<ha-card>
        <div class="message">
          ${this._failed?Y`<b>${Ft(t,"error")}</b>${Ft(t,"error_hint")}`:Ft(t,"loading")}
        </div>
      </ha-card>`;const e=this._data&&this._data.range===this._range?this._data:void 0,i=this._pool.settings;return Y`<ha-card>
      <div class="header">
        <div class="title">${this._config.title||Ft(t,"charts_title")}</div>
        <div class="ranges ${this._busy?"busy":""}" role="tablist">
          ${Yt.map(e=>Y`<button
                role="tab"
                class=${e===this._range?"selected":""}
                aria-selected=${e===this._range}
                @click=${()=>this._setRange(e)}
              >
                ${Ft(t,`range_${e}`)}
              </button>`)}
        </div>
      </div>
      ${e&&this._width?Y`
            ${this._show("show_ph")?this._linePanel(e,Ft(t,"ph"),[{points:e.ph,colour:"var(--pw-acid-text)",label:Ft(t,"ph"),decimals:2,unit:""}],i.ph,e.acidDoses,"acid"):Q}
            ${this._show("show_orp")?this._linePanel(e,Ft(t,"orp"),[{points:e.orp,colour:"var(--pw-chlorine-text)",label:Ft(t,"orp"),decimals:0,unit:" mV"}],i.orp,e.chlorineDoses,"chlorine"):Q}
            ${this._show("show_temperature")?this._linePanel(e,Ft(t,"temperature"),[{points:e.water,colour:"var(--pw-accent)",label:Ft(t,"water"),decimals:1,unit:" °C"},{points:e.air,colour:"var(--pw-air)",label:Ft(t,"air"),decimals:1,unit:" °C"}]):Q}
            <div class="bars-row">
              ${this._show("show_consumption")?this._consumptionPanel(e):Q}
              ${this._show("show_filtration")?this._filtrationPanel(e):Q}
            </div>
          `:Y`<div class="message">${Ft(t,"loading")}</div>`}
    </ha-card>`}_timeTicks(t,e,i){const o=this._lang,a=[],s=new Date(t.start),n=Math.max(Math.floor(i/64),2);if("24h"===e){const e=n>=8?3:n>=4?6:12;s.setMinutes(0,0,0),s.setHours(Math.ceil((s.getHours()+.01)/e)*e);for(let i=s.getTime();i<=t.end;i+=e*Gt)a.push({t:i,label:`${String(new Date(i).getHours()).padStart(2,"0")}:00`})}else if("7d"===e||"30d"===e){const i="7d"===e?7:30,r=Math.max(Math.ceil(i/n),1);s.setHours(0,0,0,0),s.getTime()<t.start&&s.setDate(s.getDate()+1);for(let i=0;s.getTime()<t.end;i++)i%r===0&&a.push({t:s.getTime(),label:"7d"===e?s.toLocaleDateString(o,{weekday:"short",day:"numeric"}):s.toLocaleDateString(o,{day:"numeric",month:"short"})}),s.setDate(s.getDate()+1)}else{const e=n>=12?1:n>=6?2:3;s.setDate(1),s.setHours(0,0,0,0),s.setMonth(s.getMonth()+1);for(let i=0;s.getTime()<=t.end;i++)i%e===0&&a.push({t:s.getTime(),label:s.toLocaleDateString(o,{month:"short"})}),s.setMonth(s.getMonth()+1)}return a}_formatTime(t,e){const i=this._lang,o=new Date(t);return"1y"===e?o.toLocaleDateString(i,{day:"numeric",month:"short",year:"numeric"}):o.toLocaleString(i,{weekday:"24h"===e?void 0:"short",day:"24h"===e?void 0:"numeric",month:"30d"===e?"short":void 0,hour:"2-digit",minute:"2-digit"})}_pointer(t,e,i){const o=t.currentTarget.getBoundingClientRect(),a=t.clientX-o.left,s=e.width-e.left-e.right,n=Math.min(Math.max((a-e.left)/s,0),1);this._hover=i.start+n*(i.end-i.start)}_linePanel(t,e,i,o,a=[],s){const n=this._lang,r=t.span,l={width:Math.max(this._width-34,200),height:150,left:38,right:8,top:8,bottom:20},{width:d,height:p,left:c,right:h,top:u,bottom:g}=l,m=d-c-h,_=p-u-g,f=i.flatMap(t=>t.points),v=f.length<2;let w=v?0:Math.min(...f.map(t=>{var e;return null!==(e=t.lo)&&void 0!==e?e:t.v})),b=v?1:Math.max(...f.map(t=>{var e;return null!==(e=t.hi)&&void 0!==e?e:t.v}));if(o){const t=.5*(o.band_high-o.band_low);w=Math.min(w,o.band_low-t),b=Math.max(b,o.band_high+t)}const x=.08*(b-w)||.5;w-=x,b+=x;const $=t=>c+(t-r.start)/(r.end-r.start)*m,y=t=>u+_-(t-w)/(b-w)*_,k=Jt(w,b,4),M=Qt(k),A=this._timeTicks(r,t.range,m),S=Math.max(...a.map(t=>t.v),1),E=a.length>40,C=a.length>240?[]:a,P=this._hover,z=null===P?[]:i.map(t=>({series:t,point:Ct(t.points,P)})).filter(t=>null!==t.point),H=null===P?null:Ct(a,P),D=H&&null!==P&&Math.abs(H.t-P)<(r.end-r.start)/60?H:null;return Y`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${e}</span>
        <span class="chart-legend">
          ${i.length>1?i.map(t=>Y`<span><i class="key" style="background:${t.colour}"></i>${t.label}</span>`):Q}
          ${o?Y`<span><i class="key band-key"></i>${Ft(n,"ideal_band")}</span>`:Q}
          ${s&&C.length?Y`<span><i class="key dose-key ${s} ${C[0].logged?"drop":""}"></i>${Ft(n,"dose")} ${Ft(n,s).toLowerCase()}</span>`:Q}
          ${t.pump.length?Y`<span><i class="key pump-key"></i>${Ft(n,"pump_running_band")}</span>`:Q}
        </span>
      </div>
      <div class="chart-body">
        <svg
          width=${d}
          height=${p}
          viewBox="0 0 ${d} ${p}"
          @pointermove=${t=>this._pointer(t,l,r)}
          @pointerdown=${t=>this._pointer(t,l,r)}
          @pointerleave=${()=>this._hover=null}
        >
          ${t.pump.map(t=>K`<rect class="pump-stripe" x=${$(Math.max(t.start,r.start))} y=${u} width=${Math.max($(t.end)-$(Math.max(t.start,r.start)),.5)} height=${_} />`)}
          ${o?K`<rect class="ideal" x=${c} y=${y(o.band_high)} width=${m} height=${Math.max(y(o.band_low)-y(o.band_high),0)} rx="3" />
                <line class="target" x1=${c} x2=${c+m} y1=${y(o.setpoint)} y2=${y(o.setpoint)} />`:Q}
          ${k.map(t=>K`<line class="grid-line" x1=${c} x2=${c+m} y1=${y(t)} y2=${y(t)} />
                <text class="axis" x=${c-6} y=${y(t)+3.5} text-anchor="end">${Ut(n,t,M)}</text>`)}
          ${A.map(t=>K`<line class="grid-line x" x1=${$(t.t)} x2=${$(t.t)} y1=${u} y2=${u+_} />
                <text class="axis" x=${$(t.t)} y=${p-5} text-anchor="middle">${t.label}</text>`)}
          ${C.map(t=>{if(t.logged)return Q;const e=(E?3:4)+(E?3:6)*Math.sqrt(t.v/S),i=$(t.t),o=u+_;return K`<path class="dose-mark ${null!=s?s:""}" d="M${i-e/2} ${o} L${i} ${o-e} L${i+e/2} ${o} Z" />
              ${E?Q:K`<line class="dose-line ${null!=s?s:""}" x1=${i} x2=${i} y1=${u} y2=${o-e} />`}`})}
          ${i.map(e=>{const i=(e=>{const i=e.filter(t=>void 0!==t.lo&&void 0!==t.hi);if(i.length<2||"24h"===t.range)return"";const o=i.map((t,e)=>`${e?"L":"M"}${$(t.t).toFixed(1)} ${y(t.hi).toFixed(1)}`),a=i.slice().reverse().map(t=>`L${$(t.t).toFixed(1)} ${y(t.lo).toFixed(1)}`);return`${o.join(" ")} ${a.join(" ")} Z`})(e.points);return K`${i?K`<path class="envelope" d=${i} fill=${e.colour} />`:Q}
              <path class="line" d=${(t=>{let e="",i=0;const o=Math.max((r.end-r.start)/40,72e5);for(const a of t)e+=`${e&&a.t-i<o?"L":"M"}${$(a.t).toFixed(1)} ${y(a.v).toFixed(1)} `,i=a.t;return e})(e.points)} stroke=${e.colour} />`})}
          ${C.map(t=>{var e,o,a,n,r;if(!t.logged)return Q;const l=null!==(a=Et(null!==(o=null===(e=i[0])||void 0===e?void 0:e.points)&&void 0!==o?o:[],t.t))&&void 0!==a?a:Ct(null!==(r=null===(n=i[0])||void 0===n?void 0:n.points)&&void 0!==r?r:[],t.t);if(!l)return Q;const d=(E?3:4)+(E?2:4)*Math.sqrt(t.v/S),p=$(t.t),c=Math.min(Math.max(y(l.v),u+2*d),u+_);return K`<path class="dose-drop ${null!=s?s:""} ${"external"===t.origin||"manual_log"===t.origin?"outside":""}"
              d="M${p.toFixed(1)} ${(c-2.2*d).toFixed(1)} C${(p+d).toFixed(1)} ${(c-d).toFixed(1)} ${(p+d).toFixed(1)} ${(c-.2*d).toFixed(1)} ${p.toFixed(1)} ${(c-.2*d).toFixed(1)} C${(p-d).toFixed(1)} ${(c-.2*d).toFixed(1)} ${(p-d).toFixed(1)} ${(c-d).toFixed(1)} ${p.toFixed(1)} ${(c-2.2*d).toFixed(1)} Z" />`})}
          ${v?K`<text class="axis" x=${c+m/2} y=${u+_/2} text-anchor="middle">${Ft(n,"no_data")}</text>`:Q}
          ${null!==P?K`<line class="cross" x1=${$(P)} x2=${$(P)} y1=${u} y2=${u+_} />
                ${z.map(t=>K`<circle class="cross-dot" cx=${$(t.point.t)} cy=${y(t.point.v)} r="4" stroke=${t.series.colour} />`)}`:Q}
        </svg>
        ${null!==P&&z.length?Y`<div class="tip ${$(P)>d/2?"left":""}" style="left:${$(P)}px">
              <b>${this._formatTime(P,t.range)}</b>
              ${z.map(t=>Y`<span><i class="key" style="background:${t.series.colour}"></i>${t.series.label}
                    ${Ut(n,t.point.v,t.series.decimals)}${t.series.unit}</span>`)}
              ${D&&s?this._doseTip(D,s):Q}
            </div>`:Q}
      </div>
    </div>`}_doseTip(t,e){const i=this._lang,o=[`${Ft(i,"dose")} ${Ut(i,t.v,0)} mL`];if(t.origin){const e=`origin_${t.origin}`,a=Ft(i,e);o.push(a===e?t.origin:a)}if("number"==typeof t.response&&Number.isFinite(t.response)){const a=t.response>0?"+":t.response<0?"−":"±";o.push("acid"===e?`${a}${Ut(i,Math.abs(t.response),2)} pH`:`${a}${Ut(i,Math.abs(t.response),0)} mV`)}return Y`<span><i class="key dose-key ${e} ${t.logged?"drop":""}"></i>${o.join(" · ")}</span>`}_barsPanel(t,e,i,o,a,s,n,r,l=!1){const d=this._lang,p=Math.max(this._width-34,200),c=this._width>=560,h=r&&c?Math.floor((p-12)/2)-26:p,u=130,g=38,m=h-g-8,_=102,f=a.flatMap(t=>t.points),v=1.12*Math.max(...f.map(t=>t.v),0)||1,w=t=>g+(t-e.start)/(e.end-e.start)*m,b=t=>110-t/v*_,x=Jt(0,v,3),$=Qt(x),y=Math.max(i/(e.end-e.start)*m,2),k=Math.max(.72*y/a.length,1),M=this._timeTicks(e,o,m);return Y`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${t}</span>
        <span class="chart-legend">
          ${a.map(t=>Y`<span><i class="key" style="background:${t.colour}"></i>${t.label}
                <b>${this._amount((t=>{const e=t.reduce((t,e)=>t+e.v,0);return l?t.length?e/t.length:0:e})(t.points),n,s)}</b></span>`)}
        </span>
      </div>
      <div class="chart-body">
        <svg width=${h} height=${u} viewBox="0 0 ${h} ${u}">
          ${x.map(t=>K`<line class="grid-line" x1=${g} x2=${g+m} y1=${b(t)} y2=${b(t)} />
                <text class="axis" x=${32} y=${b(t)+3.5} text-anchor="end">${Ut(d,t,$)}</text>`)}
          ${M.map(t=>K`<text class="axis" x=${w(t.t)+(i===Xt?y/2:0)} y=${125} text-anchor="middle">${t.label}</text>`)}
          ${a.map((t,a)=>t.points.filter(t=>t.v>0&&t.t+i>e.start).map(e=>{const i=w(e.t)+.14*y+a*k;return i<37||i>g+m-1?Q:K`<rect class="bar" x=${i} y=${b(e.v)} width=${Math.max(k-1,1)} height=${Math.max(110-b(e.v),1)} rx=${Math.min(k/3,3)} fill=${t.colour}>
                  <title>${this._formatTime(e.t,"24h"===o?"24h":"1y")}: ${Ut(d,e.v,n)}${s}</title>
                </rect>`}))}
          ${f.every(t=>t.v<=0)?K`<text class="axis" x=${g+m/2} y=${59} text-anchor="middle">${Ft(d,"no_data")}</text>`:Q}
        </svg>
      </div>
    </div>`}_amount(t,e,i){return" mL"===i&&t>=1e4?`${Ut(this._lang,t/1e3,1)} L`:`${Ut(this._lang,t,e)}${i}`}_consumptionPanel(t){const e=this._lang,i=Kt[t.range];return this._barsPanel(Ft(e,"consumption"),t.barSpan,i.barMs,t.range,[{points:t.acidUse,colour:"var(--pw-acid)",label:Ft(e,"acid")},{points:t.chlorineUse,colour:"var(--pw-chlorine)",label:Ft(e,"chlorine")}]," mL",0,this._show("show_filtration"))}_filtrationPanel(t){const e=this._lang,i=Kt[t.range];return this._barsPanel(Ft(e,"filtration_hours"),t.filtrationSpan,"week"===i.filtration?7*Xt:Xt,"24h"===t.range?"7d":t.range,[{points:t.filtration,colour:"var(--pw-accent)",label:Ft(e,"average")}]," h",1,this._show("show_consumption"),!0)}}te.properties={...jt.properties,_range:{state:!0},_data:{state:!0},_hover:{state:!0},_width:{state:!0},_busy:{state:!0}},te.styles=[qt,h`
      .ranges {
        display: inline-flex;
        padding: 3px;
        border-radius: 999px;
        background: var(--pw-panel);
        border: 1px solid var(--pw-panel-border);
        flex: none;
      }
      .ranges.busy {
        opacity: 0.7;
      }
      .ranges button {
        border: 0;
        background: none;
        color: var(--pw-muted);
        font: inherit;
        font-size: 12px;
        font-weight: 650;
        padding: 5px 12px;
        border-radius: 999px;
        cursor: pointer;
        white-space: nowrap;
      }
      .ranges button.selected {
        color: #04121f;
        background: var(--pw-accent);
        box-shadow: 0 0 14px var(--pw-accent-50);
      }
      :host([theme="auto"]) .ranges button.selected {
        color: var(--text-primary-color, #fff);
        box-shadow: none;
      }
      .chart {
        margin-bottom: 12px;
        padding: 10px 12px 8px;
      }
      .bars-row {
        display: grid;
        grid-template-columns: 1fr;
        gap: 0 12px;
      }
      ${It("(min-width: 560px)","pw-wide",[[".bars-row","grid-template-columns:repeat(auto-fit, minmax(0, 1fr))"]])}
      .bars-row .chart:last-child,
      .bars-row .chart {
        margin-bottom: 0;
      }
      ${It("(max-width: 559px)","pw-narrow",[[".bars-row .chart:first-child:not(:last-child)","margin-bottom:12px"]])}
      .chart-head {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 4px 12px;
        flex-wrap: wrap;
        margin-bottom: 4px;
      }
      .chart-legend {
        display: inline-flex;
        flex-wrap: wrap;
        gap: 2px 12px;
        font-size: 11.5px;
        color: var(--pw-muted);
      }
      .chart-legend span,
      .tip span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        white-space: nowrap;
      }
      .chart-legend b {
        color: var(--pw-text);
        font-weight: 650;
      }
      .key {
        width: 10px;
        height: 3px;
        border-radius: 2px;
        display: inline-block;
        flex: none;
      }
      .band-key {
        height: 8px;
        background: var(--pw-ok);
        opacity: 0.35;
      }
      .pump-key {
        height: 8px;
        background: var(--pw-accent);
        opacity: 0.22;
      }
      .dose-key {
        width: 0;
        height: 0;
        border-radius: 0;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-bottom: 8px solid var(--pw-acid);
        background: none !important;
      }
      .dose-key.chlorine {
        border-bottom-color: var(--pw-chlorine);
      }
      /* A drop: the doses of the log, drawn on the curves. */
      .dose-key.drop {
        width: 8px;
        height: 8px;
        border: 0;
        border-radius: 50% 0 50% 50%;
        transform: rotate(-45deg);
        background: var(--pw-acid-text) !important;
      }
      .dose-key.drop.chlorine {
        background: var(--pw-chlorine-text) !important;
      }
      .chart-legend .dose-key.acid {
        border-bottom-color: var(--pw-acid-text);
      }
      .chart-legend .dose-key.chlorine {
        border-bottom-color: var(--pw-chlorine-text);
      }
      .chart-body {
        position: relative;
        touch-action: pan-y;
      }
      svg {
        display: block;
        max-width: 100%;
      }
      .axis {
        fill: var(--pw-muted);
        font-size: 10px;
        font-variant-numeric: tabular-nums;
      }
      .grid-line {
        stroke: var(--pw-faint);
        stroke-width: 1;
        opacity: 0.7;
      }
      .grid-line.x {
        stroke-dasharray: 2 4;
        opacity: 0.5;
      }
      .ideal {
        fill: var(--pw-ok);
        opacity: 0.13;
      }
      .target {
        stroke: var(--pw-ok);
        stroke-width: 1;
        stroke-dasharray: 5 4;
        opacity: 0.7;
      }
      .pump-stripe {
        fill: var(--pw-accent);
        opacity: 0.09;
      }
      .line {
        fill: none;
        stroke-width: 1.8;
        stroke-linejoin: round;
        stroke-linecap: round;
      }
      .envelope {
        opacity: 0.14;
      }
      .dose-mark {
        fill: var(--pw-acid);
      }
      .dose-mark.chlorine {
        fill: var(--pw-chlorine);
      }
      .dose-line {
        stroke: var(--pw-acid);
        stroke-width: 1;
        stroke-dasharray: 1 4;
        opacity: 0.55;
      }
      .dose-line.chlorine {
        stroke: var(--pw-chlorine);
      }
      .dose-drop {
        fill: var(--pw-acid);
        stroke: var(--pw-bg-solid, rgba(6, 18, 32, 0.9));
        stroke-width: 1;
      }
      .dose-drop.chlorine {
        fill: var(--pw-chlorine);
      }
      /* Doses PoolWise did not start: hollow. */
      .dose-drop.outside {
        fill: var(--pw-bg-solid, rgba(6, 18, 32, 0.9));
        stroke: var(--pw-acid-text);
        stroke-width: 1.400;
      }
      .dose-drop.chlorine.outside {
        stroke: var(--pw-chlorine-text);
      }
      :host([theme="auto"]) .dose-drop {
        --pw-bg-solid: var(--card-background-color, #fff);
      }
      .bar {
        opacity: 0.9;
      }
      .cross {
        stroke: var(--pw-text);
        stroke-width: 1;
        opacity: 0.5;
        pointer-events: none;
      }
      .cross-dot {
        fill: var(--pw-text);
        stroke-width: 2;
        pointer-events: none;
      }
      .tip {
        position: absolute;
        top: 4px;
        transform: translateX(10px);
        display: flex;
        flex-direction: column;
        gap: 2px;
        padding: 6px 9px;
        border-radius: 10px;
        font-size: 11.5px;
        pointer-events: none;
        white-space: nowrap;
        color: var(--pw-text);
        background: rgba(6, 18, 32, 0.88);
        border: 1px solid var(--pw-panel-border);
        z-index: 1;
      }
      :host([theme="auto"]) .tip {
        background: var(--card-background-color, #fff);
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.18);
      }
      .tip.left {
        transform: translateX(calc(-100% - 10px));
      }
      .tip b {
        font-weight: 650;
      }
      ${Vt([[".chart-legend > span","right",12],[".chart-legend span > *:first-child","right",5],[".tip span > *:first-child","right",5],[".tip > * + *","top",2]])}
    `];const ee=["show_pool","show_gauges","show_sparklines","show_timeline","show_bottles","show_probes","show_explanation","show_weather"],ie=["off","simple","full"],oe=["show_ph","show_orp","show_temperature","show_consumption","show_filtration"],ae=["24h","7d","30d","1y"],se=["auto","es","en"];class ne extends mt{constructor(){super(...arguments),this._config={},this._asked=!1,this.withDosing=!1}setConfig(t){this._config={...t}}willUpdate(){var t;this.hass&&!this._asked&&(this._asked=!0,(t=this.hass,t.callWS({type:"poolwise/entries"})).then(t=>this._entries=t).catch(()=>this._entries=[]))}_set(t,e){const i={...this._config};""===e||null==e?delete i[t]:i[t]=e,"language"===t&&"auto"===e&&delete i[t],t.startsWith("show_")&&!0===e&&delete i[t],"dosing_animation"===t&&"simple"===e&&delete i[t],"force_animation"===t&&!1===e&&delete i[t],this._config=i,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:i},bubbles:!0,composed:!0}))}get _lang(){return Rt(this.hass,this._config.language)}_entrySelector(){const t=this.hass,e=this._lang,i=Ft(e,"ed_entry");if(customElements.get("ha-selector"))return Y`<ha-selector
        .hass=${t}
        .selector=${{config_entry:{integration:"poolwise"}}}
        .value=${this._config.entry_id}
        .label=${i}
        .required=${!1}
        @value-changed=${t=>{t.stopPropagation(),this._set("entry_id",t.detail.value)}}
      ></ha-selector>`;const o=this._entries||[];return Y`<label class="field">
      <span>${i}</span>
      <select
        @change=${t=>this._set("entry_id",t.target.value)}
      >
        <option value="" ?selected=${!this._config.entry_id}>
          ${1===o.length?`${o[0].title} ${Ft(e,"ed_only_entry")}`:"—"}
        </option>
        ${o.map(t=>Y`<option value=${t.entry_id} ?selected=${t.entry_id===this._config.entry_id}>
              ${t.title}
            </option>`)}
      </select>
    </label>`}render(){if(!this.hass)return Y``;const t=this._lang,e=this._config;return Y`<div class="form">
      ${this._entrySelector()}
      <label class="field">
        <span>${Ft(t,"ed_title")}</span>
        <input
          type="text"
          .value=${e.title||""}
          @change=${t=>this._set("title",t.target.value.trim())}
        />
      </label>
      <label class="field">
        <span>${Ft(t,"ed_theme")}</span>
        <select @change=${t=>this._set("theme",t.target.value)}>
          <option value="glass" ?selected=${"auto"!==e.theme}>${Ft(t,"ed_theme_glass")}</option>
          <option value="auto" ?selected=${"auto"===e.theme}>${Ft(t,"ed_theme_auto")}</option>
        </select>
      </label>
      <label class="field">
        <span>${Ft(t,"ed_language")}</span>
        <select @change=${t=>this._set("language",t.target.value)}>
          ${se.map(i=>Y`<option
                value=${i}
                ?selected=${(se.includes(e.language)?e.language:"auto")===i}
              >
                ${Ft(t,`ed_language_${i}`)}
              </option>`)}
        </select>
      </label>
      ${this.withRange?Y`<label class="field">
            <span>${Ft(t,"ed_range")}</span>
            <select @change=${t=>this._set("range",t.target.value)}>
              ${ae.map(i=>Y`<option value=${i} ?selected=${(e.range||"24h")===i}>
                    ${Ft(t,`range_${i}`)}
                  </option>`)}
            </select>
          </label>`:Q}
      ${this.withDosing?Y`<label class="field">
              <span>${Ft(t,"ed_dosing_animation")}</span>
              <select
                @change=${t=>this._set("dosing_animation",t.target.value)}
              >
                ${ie.map(i=>Y`<option
                      value=${i}
                      ?selected=${(ie.includes(e.dosing_animation)?e.dosing_animation:"simple")===i}
                    >
                      ${Ft(t,`ed_anim_${i}`)}
                    </option>`)}
              </select>
            </label>
            <label class="check">
              <input
                type="checkbox"
                .checked=${!0===e.force_animation}
                @change=${t=>this._set("force_animation",t.target.checked)}
              />
              <span>${Ft(t,"ed_force_animation")}</span>
            </label>`:Q}
      <fieldset>
        <legend>${Ft(t,"ed_sections")}</legend>
        ${this.sections.map(i=>Y`<label class="check">
              <input
                type="checkbox"
                .checked=${!1!==e[i]}
                @change=${t=>this._set(i,t.target.checked)}
              />
              <span>${Ft(t,`ed_${i}`)}</span>
            </label>`)}
      </fieldset>
    </div>`}}ne.properties={hass:{attribute:!1},_config:{state:!0},_entries:{state:!0}},ne.styles=h`
    .form {
      display: flex;
      flex-direction: column;
      gap: 16px;
      color: var(--primary-text-color);
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 13px;
    }
    .field > span,
    legend {
      color: var(--secondary-text-color);
      font-size: 12px;
    }
    input[type="text"],
    select {
      font: inherit;
      font-size: 14px;
      color: var(--primary-text-color);
      background: var(--input-fill-color, var(--secondary-background-color, transparent));
      border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.4));
      border-radius: 8px;
      padding: 10px 12px;
      min-height: 42px;
      box-sizing: border-box;
    }
    input[type="text"]:focus,
    select:focus {
      outline: 2px solid var(--primary-color);
      outline-offset: -1px;
    }
    fieldset {
      border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.4));
      border-radius: 8px;
      margin: 0;
      padding: 8px 12px 12px;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
      gap: 6px 12px;
    }
    .check {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
      min-height: 32px;
      cursor: pointer;
    }
    .check input {
      width: 18px;
      height: 18px;
      accent-color: var(--primary-color);
    }
  `;const re=36e5,le=24*re,de=new Set(["dosing","dose_requested"]),pe=["acid","chlorine"],ce=[0,1,2,3,4,5,6],he=[0,1,2,3,4],ue={acid:{bubbles:374,x:346,y:93},chlorine:{bubbles:352,x:370,y:97}},ge={sunny:"M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM12 1v3M12 20v3M1 12h3M20 12h3M4.200 4.200l2.100 2.100M17.700 17.700l2.100 2.100M4.200 19.800l2.100-2.100M17.700 6.300l2.100-2.100","clear-night":"M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z",cloudy:"M7 19a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 9.500a4.750 4.750 0 0 1-.500 9.500H7z",partlycloudy:"M8 5a4 4 0 0 1 7.500 1.500M8 5 6.500 3.500M12 2v1.500M3.500 8H5M8 20a4 4 0 0 1-.500-7.970A5.500 5.500 0 0 1 18 11.500a4.250 4.250 0 0 1-.500 8.500H8z",rainy:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 18l-1 3M12 18l-1 3M16 18l-1 3",snowy:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 19h.010M12 19h.010M16 19h.010M10 22h.010M14 22h.010",lightning:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM13 12l-3 5h4l-3 5",fog:"M7 13a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 3.500a4.750 4.750 0 0 1-.500 9.500H7zM4 17h16M6 21h12",windy:"M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8a2.500 2.500 0 1 1-2.500 2.500"},me={pouring:"rainy",hail:"rainy","snowy-rainy":"snowy","lightning-rainy":"lightning","windy-variant":"windy",exceptional:"cloudy"};let _e="undefined"!=typeof navigator&&"number"==typeof navigator.hardwareConcurrency&&navigator.hardwareConcurrency<=4||void 0,fe=!1;function ve(t){const e=new Date(t);return`${String(e.getHours()).padStart(2,"0")}:${String(e.getMinutes()).padStart(2,"0")}`}function we(t,e,i){let o=`M0 ${t}`;for(let t=0;t<800;t+=i)o+=` q ${i/4} ${-e} ${i/2} 0 t ${i/2} 0`;return`${o} V 170 H 0 Z`}const be=[we(44,7,200),we(50,5,160),we(56,4,100)];function xe(t,e,i,o){const a=o*Math.PI/180;return[t+i*Math.cos(a),e+i*Math.sin(a)]}function $e(t,e,i,o,a){const[s,n]=xe(t,e,i,o),[r,l]=xe(t,e,i,a),d=a-o>180?1:0;return`M ${s.toFixed(2)} ${n.toFixed(2)} A ${i} ${i} 0 ${d} 1 ${r.toFixed(2)} ${l.toFixed(2)}`}class ye extends jt{constructor(){super(...arguments),this._history={at:0,ph:[],orp:[],pump:[]},this._visible=!0,this._onScreen=!0,this._detail=null,this._logging=null,this._logValue="",this._logError=!1,this._slow=!0===_e,this._animating=!1,this._onVisibility=()=>this._syncVisible(),this._fetching=!1,this.breakpoints={wide:620,narrow:380}}static getConfigElement(){return document.createElement("poolwise-card-editor")}static getStubConfig(){return{theme:"glass"}}setConfig(t){if(!t)throw new Error("Invalid configuration");this._config={...t}}getCardSize(){return 9}getGridOptions(){return{columns:12,min_columns:4,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>{this._maybeFetchHistory(),this._visible&&this.requestUpdate()},6e4),"IntersectionObserver"in window&&(this._observer=new IntersectionObserver(t=>{this._onScreen=t.some(t=>t.isIntersecting),this._syncVisible()}),this._observer.observe(this)),document.addEventListener("visibilitychange",this._onVisibility),this._syncVisible()}updated(){var t;this._animating&&this._visible&&void 0===_e&&!0!==(null===(t=this._config)||void 0===t?void 0:t.force_animation)&&function(t){if(fe||void 0!==_e)return;fe=!0;let e=0,i=0;const o=a=>{i||(i=a),e++,a-i<2e3?window.requestAnimationFrame(o):(fe=!1,document.hidden||(_e=(a-i)/Math.max(e-1,1)>40,t(_e)))};window.requestAnimationFrame(o)}(t=>{t&&(this._slow=!0)})}_syncVisible(){const t=this._onScreen&&!document.hidden;t!==this._visible&&(this._visible=t)}disconnectedCallback(){var t;super.disconnectedCallback(),window.clearInterval(this._timer),null===(t=this._observer)||void 0===t||t.disconnect(),document.removeEventListener("visibilitychange",this._onVisibility)}poolReady(){this._history={at:0,ph:[],orp:[],pump:[]},this._maybeFetchHistory()}_show(t){var e;return!1!==(null===(e=this._config)||void 0===e?void 0:e[t])}_maybeFetchHistory(){if(!this.hass||!this._pool||this._fetching)return;const t=Date.now();if(t-this._history.at<3e5)return;const e=this._pool,i=e.entities.ph,o=e.entities.orp,a=e.entities.pump_running,s=new Date(t-24*re);this._fetching=!0,$t(this.hass,[i,o,a],s,new Date(t)).then(e=>{const n={start:s.getTime(),end:t};this._history={at:t,ph:Mt(yt(e[i]),n,144),orp:Mt(yt(e[o]),n,144),pump:kt(e[a],t)}}).catch(()=>{this._history={...this._history,at:t}}).finally(()=>{this._fetching=!1})}renderCard(){if(!this._config||!this.hass)return Y``;if(!this._pool)return Y`<ha-card>
        <div class="message">
          ${this._failed?Y`<b>${Ft(this._lang,"error")}</b>${Ft(this._lang,"error_hint")}`:Ft(this._lang,"loading")}
        </div>
      </ha-card>`;const t=this._show("show_gauges"),e=this._animation();return Y`<ha-card
      class="anim-${e.level} ${e.still?"anim-still":""} ${this._visible?"":"paused"}"
    >
      ${this._renderHeader()}
      <div class="layout">
        ${this._show("show_pool")?this._renderPool():Q}
        ${t?Y`<div class="gauges">
              ${this._renderGauge("ph","acid")}${this._renderGauge("orp","chlorine")}
            </div>`:Q}
        ${this._show("show_timeline")?this._renderTimeline():Q}
        ${this._show("show_bottles")?this._renderBottles():Q}
        ${this._show("show_probes")?this._renderProbes():Q}
        ${this._show("show_explanation")?this._renderExplanation():Q}
      </div>
    </ha-card>`}_renderHeader(){var t,e;const i=this._lang,o=this.entity("filtration_status"),a="boost"===(null==o?void 0:o.state)?"warn":"running"===(null==o?void 0:o.state)?"accent":"pending"===(null==o?void 0:o.state)?"":"ok";return Y`<div class="header">
      <svg class="logo" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M2 16c1.7 0 1.7 1.5 3.3 1.5S7 16 8.700 16s1.700 1.500 3.300 1.500S13.700 16 15.300 16s1.700 1.500 3.400 1.500S20.300 16 22 16M2 20c1.700 0 1.700 1.500 3.300 1.500S7 20 8.700 20s1.700 1.500 3.300 1.500 1.700-1.500 3.300-1.500 1.700 1.500 3.400 1.500S20.300 20 22 20"
        />
        <path d="M12 3c2.600 3 4 5 4 7a4 4 0 0 1-8 0c0-2 1.400-4 4-7z" />
      </svg>
      <div class="title">${(null===(t=this._config)||void 0===t?void 0:t.title)||(null===(e=this._pool)||void 0===e?void 0:e.title)||"PoolWise"}</div>
      ${this.on("interlock_alarm")?Y`<span class="chip bad">${this._alarmIcon()}${Ft(i,"interlock")}</span>`:Q}
      ${this.on("urgency")?Y`<span class="chip warn"><span class="dot"></span>${Ft(i,"urgency")}</span>`:Q}
      ${o?Y`<span class="chip ${a}"
            ><span class="dot"></span>${this.stateText("filtration_status")}</span
          >`:Q}
    </div>`}_alarmIcon(){return Y`<svg class="alarm-icon" viewBox="0 0 24 24" role="img" aria-label=${Ft(this._lang,"alarm")}>
      <path d=${"M12 2 1 21h22L12 2zm-1 7h2v6h-2V9zm0 8h2v2h-2v-2z"} />
    </svg>`}_hasPump(t){var e,i,o;return!1!==(null===(o=null===(i=null===(e=this._pool)||void 0===e?void 0:e.settings.dosing)||void 0===i?void 0:i[t])||void 0===o?void 0:o.pump)}_hasBottle(t){var e,i,o;return!1!==(null===(o=null===(i=null===(e=this._pool)||void 0===e?void 0:e.settings.dosing)||void 0===i?void 0:i[t])||void 0===o?void 0:o.bottle)}_animation(){var t,e;const i=null===(t=this._config)||void 0===t?void 0:t.dosing_animation;let o="off"===i||"full"===i?i:"simple",a=!1;return"off"===o?{level:o,still:a}:"function"==typeof window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches?{level:"simple",still:!0}:(!this._slow&&!0!==_e||!0===(null===(e=this._config)||void 0===e?void 0:e.force_animation)||("full"===o?o="simple":a=!0),{level:o,still:a})}_dose(t){var e,i,o;if(!this._hasPump(t))return{kind:"idle"};const a=this.entity(`${t}_dose`),s="acid"===t?null===(e=this._pool)||void 0===e?void 0:e.sources.acid_pump_state:null===(i=this._pool)||void 0===i?void 0:i.sources.chlorine_pump_state,n=!0===xt(this.hass,s);if("no_flow"===(null==a?void 0:a.state)||n&&!1===this.on("pump_running"))return{kind:"no_flow",sensor:a};if("dosing"===(null==a?void 0:a.state)||n)return{kind:"dosing",sensor:a};if(!a){const e=null===(o=this.entity(`${t}_status`))||void 0===o?void 0:o.state;return{kind:e&&de.has(e)?"dosing":"idle"}}const r=a.attributes.last_dose;if(r&&"object"==typeof r){const t=this._age(r.ended_at);if(null!==t&&t<18e5)return{kind:"last",sensor:a,last:r}}return{kind:"idle",sensor:a}}_amount(t,e="mL",i=1e3){const o=this._lang,a=t>=i;return"g"===e?a?`${Ut(o,t/1e3,1)} kg`:`${Ut(o,t,0)} g`:a?`${Ut(o,t/1e3,1)} L`:`${Ut(o,t,0)} mL`}_response(t,e){if("number"!=typeof e||!Number.isFinite(e))return null;const i=e>0?"+":e<0?"−":"±",o=Math.abs(e);return"acid"===t?`${i}${Ut(this._lang,o,2)} pH`:`${i}${Ut(this._lang,o,0)} mV`}_toggleDetail(t){this._detail=this._detail===t?null:t}_renderPill(t,e){var i,o;const a=this._lang;if("idle"===e.kind)return Q;const s=Ft(a,t),n=null!==(o=null===(i=e.sensor)||void 0===i?void 0:i.attributes)&&void 0!==o?o:{},r=this._detail===t,l=()=>this._toggleDetail(t);if("no_flow"===e.kind)return Y`<button class="chip pill bad ${t}" aria-expanded=${r} @click=${l}>
        ${this._alarmIcon()}${Ft(a,"dose_no_flow")} · ${s}
      </button>`;if("last"===e.kind){const i=e.last,o=this._response(t,i.response);return Y`<button class="chip pill last ${t}" aria-expanded=${r} @click=${l}>
        ${Ft(a,"dose_last",{product:s.toLowerCase(),volume:this._amount(Number(i.volume_ml)||0),time:ve(Date.parse(i.ended_at))})}${o?Y` · <b>${o}</b>`:Q}
      </button>`}const d=Number(n.volume_ml),p=Number(n.target_ml),c=Number(n.remaining_minutes);let h=s;return e.sensor&&Number.isFinite(d)&&(h=null!=n.target_ml&&Number.isFinite(p)&&p>0?Ft(a,"dose_progress",{product:s,done:Ut(a,d,0),target:Ut(a,p,0)}):Ft(a,"dose_volume",{product:s,done:Ut(a,d,0)}),null!=n.remaining_minutes&&Number.isFinite(c)&&(h+=` · ${Ft(a,"dose_minutes",{minutes:Math.max(Math.ceil(c),0)})}`)),Y`<button class="chip pill dose ${t}" aria-expanded=${r} @click=${l}>
      <span class="dot"></span>${h}
    </button>`}_renderDetail(t,e){var i,o,a;if(this._detail!==t||"idle"===e.kind)return Q;const s=this._lang,n="last"===e.kind?e.last:null!==(o=null===(i=e.sensor)||void 0===i?void 0:i.attributes)&&void 0!==o?o:{},r=(t,e)=>{if("string"!=typeof e||!e)return null;const i=`${t}_${e}`,o=Ft(s,i);return o===i?e:o},l=r("origin",n.origin),d=r("mode",null===(a=e.sensor)||void 0===a?void 0:a.attributes.mode),p=Date.parse(n.started_at),c=Date.parse(n.ended_at),h=[];return l&&h.push([Ft(s,"dose_origin"),l]),Number.isFinite(p)&&h.push([Ft(s,"dose_started"),ve(p)]),"last"===e.kind&&Number.isFinite(c)&&h.push([Ft(s,"dose_ended"),ve(c)]),d&&"last"!==e.kind&&h.push([Ft(s,"dose_mode"),d]),h.length?Y`<div class="dose-detail ${t}">
      <b>${Ft(s,t)}</b>
      ${h.map(([t,e])=>Y`<span><i>${t}</i> ${e}</span>`)}
    </div>`:Q}_renderWeather(){var t,e;if(!this._show("show_weather"))return Q;const i=this._lang,o=this._pool,a=this.eid("air_temperature")?this.value("air_temperature"):bt(this.hass,o.sources.air_temperature),s=this.value("uv_index"),n=null===(t=wt(this.hass,o.sources.weather))||void 0===t?void 0:t.state,r=n?ge[null!==(e=me[n])&&void 0!==e?e:n]:void 0;if(null===a&&null===s&&!r)return Q;const l=[];return null!==a&&l.push(Y`<span>${Ft(i,"air")} ${Ut(i,a,1)} °C</span>`),null!==s&&l.push(Y`<span>${Ft(i,"uv")} ${Ut(i,s,s%1?1:0)}</span>`),Y`<div class="weather">
      ${r?Y`<svg viewBox="0 0 24 24" aria-hidden="true"><path d=${r} /></svg>`:Q}
      ${l.map((t,e)=>e?Y` <span class="sep">·</span> ${t}`:t)}
    </div>`}_renderPool(){var t;const e=this.hass,i=this._lang,o=this._pool,a=this.entity("water_temperature");let s=this.value("water_temperature");const n=!0===(null==a?void 0:a.attributes.stale),r=this.on("pump_running");let l=!1,d=null,p=!1;const c=this._validIn(o.settings.temperature_min_run);if(null===s){const t=bt(e,o.sources.water_temperature);null!==t?(s=t,l=!0,d=null!=c?c:Ft(i,!0===r?"not_validated":"no_flow")):d=c}else{const t=this._age(null==a?void 0:a.attributes.measured_at);null!==c&&(n||null!==t&&t>le)?d=c:null!==t&&t>le?(d=this._ago(t),p=n):n&&(d=Ft(i,"stale"),p=!0)}const h={acid:this._dose("acid"),chlorine:this._dose("chlorine")},u=this._animation();this._animating="off"!==u.level&&!u.still&&pe.some(t=>"dosing"===h[t].kind||"no_flow"===h[t].kind);const[g,m,_]=function(t){const e=null!=t?t:24,i=Math.min(Math.max((e-12)/20,0),1),o=214-44*i;return[`hsl(${o} 92% ${62+6*i}%)`,`hsl(${o+4} 88% ${42+6*i}%)`,`hsl(${o+10} 85% ${20+6*i}%)`]}(s),f=!0===this.on("boost_active"),v=null===(t=this.entity("boost_end"))||void 0===t?void 0:t.state,w=this.value("boost_duration");let b="";if(f&&v){const t=Math.max(0,Math.round((Date.parse(v)-Date.now())/6e4));b=t>=60?`${Math.floor(t/60)} h ${String(t%60).padStart(2,"0")} min`:`${t} min`}const x=Ft(i,!0===r?"pump_on":!1===r?"pump_off":"pump_unknown");return Y`<div
      class="pool ${r?"running":""}"
      style="--pw-water-light:${g};--pw-water-mid:${m};--pw-water-deep:${_}"
    >
      <svg class="water" viewBox="0 0 400 170" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
        <defs>
          <linearGradient id="pw-depth" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="var(--pw-water-mid)" />
            <stop offset="1" stop-color="var(--pw-water-deep)" />
          </linearGradient>
          <linearGradient id="pw-sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="var(--pw-water-light)" stop-opacity="0.05" />
            <stop offset="1" stop-color="var(--pw-water-light)" stop-opacity="0.22" />
          </linearGradient>
          <radialGradient id="pw-glint" cx="0.5" cy="0.5" r="0.5">
            <stop offset="0" stop-color="#fff" stop-opacity="0.55" />
            <stop offset="1" stop-color="#fff" stop-opacity="0" />
          </radialGradient>
        </defs>
        <rect width="400" height="170" fill="url(#pw-sky)" />
        <g class="wave w1"><path d=${be[0]} fill="var(--pw-water-light)" opacity="0.35" /></g>
        <g class="wave w2"><path d=${be[1]} fill="var(--pw-water-mid)" opacity="0.7" /></g>
        <g class="wave w3"><path d=${be[2]} fill="url(#pw-depth)" /></g>
        <g class="caustics">
          <ellipse cx="90" cy="118" rx="60" ry="7" fill="url(#pw-glint)" opacity="0.5" />
          <ellipse cx="250" cy="140" rx="80" ry="8" fill="url(#pw-glint)" opacity="0.35" />
          <ellipse cx="340" cy="104" rx="46" ry="5" fill="url(#pw-glint)" opacity="0.4" />
        </g>
        <g class="jet">
          <rect x="390" y="88" width="14" height="14" rx="4" fill="rgba(255,255,255,0.75)" />
          <rect x="386" y="91" width="6" height="8" rx="2" fill="rgba(255,255,255,0.9)" />
          ${[0,1,2].map(t=>K`<rect class="streak s${t}" x="344" y=${90+4.5*t} width="38" height="1.600" rx="0.800" fill="#fff" />`)}
        </g>
        ${pe.map(t=>this._renderDoser(t,h[t],u.level))}
      </svg>
      <div class="pool-overlay">
        <div class="temps">
          <div class="water-temp ${l?"raw":""}">
            <span class="big">${Ut(i,s,1)}</span><span class="unit">°C</span>
          </div>
          <div class="sub">
            ${Ft(i,"water")}${d?Y` · <span class=${p?"warn-text":"note-text"}>${d}</span>`:Q}
          </div>
          ${this._renderWeather()}
        </div>
        <div class="pool-bottom">
          ${pe.map(t=>this._renderDetail(t,h[t]))}
          <div class="pool-actions">
            <span class="chip ${r?"accent":""} pump-chip">
              <svg class="fan ${r?"spin":""}" viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="M12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm.500-9c4.500 0 4.600 3.600 2.200 4.800-1 .500-1.400 1.600-1.600 2.500.400.200.800.500 1.100.900 3.700-2 7.700-1.200 7.700 2.300 0 4.500-3.600 4.600-4.800 2.200-.500-1-1.600-1.400-2.500-1.600-.200.400-.500.800-.900 1.100 2 3.700 1.200 7.700-2.300 7.700-4.500 0-4.600-3.600-2.200-4.800 1-.500 1.400-1.600 1.600-2.500-.400-.200-.800-.500-1.100-.900-3.700 2-7.700 1.200-7.700-2.300 0-4.500 3.600-4.600 4.800-2.200.500 1 1.600 1.400 2.500 1.600.200-.400.500-.800.900-1.100-2-3.700-1.200-7.700 2.300-7.700z"
                />
              </svg>
              ${x}
            </span>
            ${pe.map(t=>this._renderPill(t,h[t]))}
            <button
              class="boost ${f?"active":""}"
              @click=${this._toggleBoost}
              ?disabled=${!this.eid(f?"cancel_boost":"boost")}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M13 2 4.500 13.500H11L10 22l8.500-11.500H12L13 2z" />
              </svg>
              <span>
                ${f?Ft(i,"boost_cancel"):null!==w?Ft(i,"boost_start",{hours:Ut(i,w,w%1?1:0)}):Ft(i,"boost")}
                ${f&&b?Y`<small>${Ft(i,"boost_left",{time:b})}</small>`:Q}
              </span>
            </button>
          </div>
        </div>
      </div>
    </div>`}_age(t){const e="string"==typeof t?Date.parse(t):NaN;return Number.isFinite(e)?Math.max(Date.now()-e,0):null}_ago(t){const e=Math.floor(t/re);return e>=72?Ft(this._lang,"ago_days",{days:Math.floor(e/24)}):Ft(this._lang,"ago_hours",{hours:e})}_validIn(t){var e;if(!t||!0!==this.on("pump_running"))return null;const i=this._age(null===(e=this.entity("pump_running"))||void 0===e?void 0:e.attributes.since);if(null===i)return null;const o=Math.ceil(t-i/6e4);return o>0?Ft(this._lang,"valid_in",{minutes:o}):null}_renderDoser(t,e,i){if("off"===i||!this._hasPump(t))return Q;const o="dosing"===e.kind||"no_flow"===e.kind,a="dosing"===e.kind,s=ue[t],n=26;return K`<g class="dosing ${t} ${o?"on":""} ${a?"flow":""}">
      ${"full"===i?K`<g class="doser">
            <path class="tube" d="M${s.x} ${34} V${s.y-9} Q${s.x} ${s.y} ${s.x+9} ${s.y} H${388}" />
            <rect class="trail" x=${318} y=${s.y-1.3} width="70" height="2.600" rx="1.300" />
            ${he.map(t=>K`<circle class="drop d${t}" cx=${s.x} cy=${36} r="1.600" />`)}
            <circle class="halo" cx=${s.x} cy=${n} r="11" />
            <circle class="head" cx=${s.x} cy=${n} r="8" />
            <g class="rotor" style="transform-origin:${s.x}px ${n}px">
              ${[0,120,240].map(t=>{const[e,i]=xe(s.x,n,4.6,t);return K`<circle class="roller" cx=${e.toFixed(2)} cy=${i.toFixed(2)} r="1.900" />`})}
            </g>
          </g>`:Q}
      <g class="bubbles">
        ${ce.map(t=>K`<circle class="bubble b${t}" cx=${s.bubbles+7*t%16-8} cy="104" r=${1.6+t%3*.9} />`)}
      </g>
    </g>`}_toggleBoost(){if(!this.hass)return;const t=!0===this.on("boost_active"),e=this.eid(t?"cancel_boost":"boost");e&&this.hass.callService("button","press",{entity_id:e})}_renderGauge(t,e){var i,o,a;const s=this._lang,n=null===(i=this._pool)||void 0===i?void 0:i.settings[t],r=this.entity(t);let l=this.value(t);const d="ph"===t?2:0,p=!1!==(null==r?void 0:r.attributes.valid_now);let c=!1,h=null;if(null===l||!p){const e=this._validIn(null===(o=this._pool)||void 0===o?void 0:o.settings.min_flow_minutes);if(null===l){const i=bt(this.hass,null===(a=this._pool)||void 0===a?void 0:a.sources[t]);null!==i?(l=i,c=!0,h=null!=e?e:Ft(s,!0===this.on("pump_running")?"not_validated":"no_flow")):h=e}else{const t=this._age(null==r?void 0:r.attributes.measured_at);h=null!=e?e:null!==t&&t>le?this._ago(t):null}}const u="ph"===t?this._history.ph:this._history.orp,g=60,m=58;let _=Q,f=Q,v=Q,w="none";if(n){const t=.08*(n.alarm_high-n.alarm_low),e=n.alarm_low-t,i=n.alarm_high+t,o=t=>150+240*Math.min(Math.max((t-e)/(i-e),0),1);_=K`<path class="band" d=${$e(g,m,46,o(n.band_low),o(n.band_high))} />`;const[a,s]=xe(g,m,38,o(n.setpoint)),[r,d]=xe(g,m,54,o(n.setpoint));if(v=K`<line class="setpoint" x1=${a} y1=${s} x2=${r} y2=${d} />`,null!==l){c||(w=l<n.alarm_low||l>n.alarm_high?"bad":l<n.band_low||l>n.band_high?"warn":"ok");const[t,e]=xe(g,m,46,o(l));f=K`<circle class="marker-glow" cx=${t} cy=${e} r="9" /><circle class="marker" cx=${t} cy=${e} r="5" />`}}let b=Q;if(null!==l&&!c&&u.length>1){const e=Et(u,Date.now()-re);if(e){const i=l-e.v,o="ph"===t?.03:5;b=Y`<span class="trend" title="1 h">
          <svg viewBox="0 0 24 24" style="transform:rotate(${i>o?-40:i<-o?40:0}deg)" aria-hidden="true">
            <path d="M4 12h14m-5-6 6 6-6 6" />
          </svg>
          ${i>0?"+":i<0?"−":"±"}${Ut(s,Math.abs(i),d)}
        </span>`}}const x=this.stateText(`${e}_status`),$=!0===this.on(`${e}_blocked`),y=!0===this.on(`${t}_alarm`),k=y||"bad"===w;return Y`<div class="panel gauge ${e} ${w} ${p?"":"invalid"} ${c?"raw":""}">
      <div class="gauge-top">
        <span class="gauge-name">
          <span class="label">${Ft(s,t)}</span>${k?this._alarmIcon():Q}
        </span>
        ${h?Y`<span class="flag">${h}</span>`:b}
      </div>
      <svg class="dial" viewBox="0 0 120 92" aria-hidden="true">
        <path class="track" d=${$e(g,m,46,150,390)} />
        ${_}${v}${f}
        <text class="reading" x=${g} y=${64} text-anchor="middle">${Ut(s,l,d)}</text>
        <text class="reading-unit" x=${g} y=${80} text-anchor="middle">
          ${"orp"===t?"mV":n?`${Ft(s,"setpoint")} ${Ut(s,n.setpoint,1)}`:""}
        </text>
      </svg>
      ${this._show("show_sparklines")?this._renderSparkline(u,n):Q}
      <div class="gauge-status ${$||y?"bad-text":""}">
        ${$||y?this._alarmIcon():Y`<span class="swatch ${e}"></span>`}
        <span class="ellipsis">${Ft(s,e)}: ${$?Ft(s,"blocked"):null!=x?x:"—"}</span>
      </div>
      ${this._renderManual(e)}
    </div>`}_renderManual(t){if(this._hasPump(t))return Q;const e=this._lang,i=Ft(e,t).toLowerCase(),o="acid"===t?this.entity("acid_suggested_dose"):void 0,a="g"===(null==o?void 0:o.attributes.unit)?"g":"mL",s="acid"===t?this.value("acid_suggested_dose"):null,n=Number(null==o?void 0:o.attributes.add_now);let r=Q;null!==s&&s>0?r=Y`<div class="suggest" title=${(null==o?void 0:o.attributes.safety_note)||""}>
        <b>${Ft(e,"suggest_add",{amount:this._amount(s,a,500),product:i})}</b>
        ${Number.isFinite(n)&&n>0?Y`<small>${Ft(e,"suggest_half",{amount:this._amount(n,a,500)})}</small>`:Q}
      </div>`:null!==s&&(r=Y`<div class="suggest"><small>${Ft(e,"suggest_none",{product:i})}</small></div>`);const l=this._logging===t;return Y`<div class="manual ${t}">
      ${r}
      ${l?Y`<form class="log" @submit=${e=>this._submitLog(e,t)}>
            <label>
              <span class="muted">${Ft(e,"log_volume")}</span>
              <input
                type="number"
                inputmode="decimal"
                min="0"
                step="any"
                required
                .value=${this._logValue}
                @input=${t=>this._logValue=t.target.value}
              />
              <span class="muted">${a}</span>
            </label>
            <button type="submit" class="small-button primary">${Ft(e,"log_confirm")}</button>
            <button type="button" class="small-button" @click=${()=>this._logging=null}>
              ${Ft(e,"log_cancel")}
            </button>
            ${this._logError?Y`<span class="bad-text small">${Ft(e,"log_failed")}</span>`:Q}
          </form>`:Y`<button
            class="small-button"
            @click=${()=>this._openLog(t,null!==s&&s>0?s:null)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z" /></svg>
            ${Ft(e,"log_dose")}
          </button>`}
    </div>`}_openLog(t,e){this._logging=t,this._logError=!1,this._logValue=null!==e?String(Math.round(e)):""}_submitLog(t,e){t.preventDefault();const i=Number(this._logValue.replace(",","."));this.hass&&this._pool&&Number.isFinite(i)&&!(i<=0)&&(this._logError=!1,this.hass.callService("poolwise","log_manual_dose",{config_entry_id:this._pool.entry_id,product:e,volume:i}).then(()=>{this._logging===e&&(this._logging=null)}).catch(()=>{this._logError=!0}))}_renderSparkline(t,e){const i=200,o=34;if(t.length<2)return Y`<svg class="spark" viewBox="0 0 ${i} ${o}" preserveAspectRatio="none"></svg>`;const a=Date.now(),s=a-24*re;let n=Math.min(...t.map(t=>t.v)),r=Math.max(...t.map(t=>t.v));e&&(n=Math.min(n,e.band_low),r=Math.max(r,e.band_high));const l=.12*(r-n)||1;n-=l,r+=l;const d=t=>(t-s)/(a-s)*i,p=t=>o-(t-n)/(r-n)*o,c=t.map((t,e)=>`${e?"L":"M"}${d(t.t).toFixed(1)} ${p(t.v).toFixed(1)}`).join(" "),h=`${c} L${d(t[t.length-1].t).toFixed(1)} 34 L${d(t[0].t).toFixed(1)} 34 Z`;return Y`<svg class="spark" viewBox="0 0 ${i} ${o}" preserveAspectRatio="none" aria-hidden="true">
      ${e?K`<rect class="spark-band" x="0" width=${i} y=${p(e.band_high)} height=${Math.max(p(e.band_low)-p(e.band_high),0)} />`:Q}
      <path class="spark-area" d=${h} />
      <path class="spark-line" d=${c} />
    </svg>`}_planSlots(){var t,e;const i=null===(e=wt(this.hass,null===(t=this._pool)||void 0===t?void 0:t.sources.plan))||void 0===e?void 0:e.attributes.plan;if(!Array.isArray(i))return[];const o=[];for(const t of i){const e=Date.parse(null==t?void 0:t.start),i=Number(null==t?void 0:t.hours);!Number.isFinite(e)||!Number.isFinite(i)||i<=0||o.push({start:e,end:e+i*re,grid:!0===t.grid})}return o}_renderTimeline(){var t;const e=this._lang,i=this._pool,o=Date.now(),a=Pt(i.settings.day_start,0),s=function(t,e){const i=new Date(t-36e5*e);return i.setHours(0,0,0,0),i.getTime()+36e5*e}(o,a),n=s+24*re,r=t=>Math.min(Math.max((t-s)/(n-s)*100,0),100),l=this.value("filtered_hours_today"),d=this.value("guaranteed_hours"),p=this.value("maximum_hours"),c=null===(t=this.entity("filtration_deadline"))||void 0===t?void 0:t.state;let h=c?Date.parse(c):NaN;Number.isFinite(h)||(h=s+(Pt(i.settings.deadline,17)-a+24)%24*re);const u=!0===this.on("pump_running"),g=this._history.pump.map(t=>({start:Math.max(t.start,s),end:Math.min(t.end>=this._history.at&&u?o:t.end,o)})).filter(t=>t.end>t.start),m=this._planSlots().filter(t=>t.end>o&&t.start<n),_=Math.max((null!=d?d:0)-(null!=l?l:0),0);let f=null;if(!m.length&&_>.05){const t=Math.max(o,Math.min(h,n)-_*re);f={start:t,end:Math.min(t+_*re,n)}}const v=(t,e)=>K`<rect class=${e} x=${10*r(t.start)} y="0" width=${Math.max(10*(r(t.end)-r(t.start)),1.5)} height="30" rx="2" />`,w=m.some(t=>!t.grid),b=m.some(t=>t.grid);return Y`<div class="panel timeline">
      <div class="row-head">
        <span class="label">${Ft(e,"filtration")}</span>
        <span class="hours">
          <b>${Ft(e,"hours_of",{done:Ut(e,l,1),target:Ut(e,d,1)})}</b>
          ${null!==p?Y`<span class="muted"> · ${Ft(e,"hours_max",{max:Ut(e,p,1)})}</span>`:Q}
        </span>
      </div>
      <div class="bar-wrap">
        <svg class="bar" viewBox="0 0 1000 30" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <pattern id="pw-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="4" height="8" fill="currentColor" />
            </pattern>
          </defs>
          <rect class="bar-track" x="0" y="0" width="1000" height="30" rx="6" />
          ${m.map(t=>v(t,t.grid?"slot grid":"slot solar"))}
          ${f?v(f,"slot pending"):Q}
          ${g.map(t=>v(t,"slot done"))}
        </svg>
        ${h>=s&&h<=n?Y`<div class="mark deadline" style="left:${r(h)}%" title=${Ft(e,"deadline")}>
              <span></span>
            </div>`:Q}
        <div class="mark now" style="left:${r(o)}%"><span></span></div>
      </div>
      <div class="ticks">
        ${[0,6,12,18,24].map(t=>{const e=(Math.round(a)+t)%24;return Y`<span style="left:${t/24*100}%">${String(e).padStart(2,"0")}</span>`})}
      </div>
      <div class="legend">
        <span><i class="key done"></i>${Ft(e,"done")}</span>
        ${w?Y`<span><i class="key solar"></i>${Ft(e,"solar")}</span>`:Q}
        ${b?Y`<span><i class="key grid"></i>${Ft(e,"grid")}</span>`:Q}
        ${f?Y`<span><i class="key pending"></i>${Ft(e,"pending")}</span>`:Q}
        <span><i class="key deadline"></i>${Ft(e,"deadline")}
          ${new Date(h).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"})}</span>
      </div>
    </div>`}_renderBottles(){const t=pe.filter(t=>this._hasBottle(t));return t.length?Y`<div class="bottles ${1===t.length?"single":""}">
      ${t.map(t=>this._renderBottle(t))}
    </div>`:Q}_renderBottle(t){const e=this._lang,i=this.value(`${t}_remaining_percent`),o=this.value(`${t}_remaining`),a=this.value(`${t}_days_remaining`),s=!0===this.on(`${t}_bottle_low`),n=null!==i&&i<=0,r=Math.min(Math.max(null!=i?i:0,0),100)/100*40+4,l=this.value(`${t}_dosed_today`);return Y`<div class="panel bottle ${t} ${s?"low":""}">
      <svg viewBox="0 0 34 56" aria-hidden="true">
        <defs>
          <clipPath id="pw-bottle-${t}">
            <path d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
          </clipPath>
        </defs>
        <g clip-path="url(#pw-bottle-${t})">
          <rect class="bottle-bg" x="0" y="0" width="34" height="56" />
          <rect class="bottle-fill" x="0" y="12" width="34" height="44" style="transform:scaleY(${(r/44).toFixed(4)})" />
        </g>
        <path class="bottle-outline" d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
      </svg>
      <div class="bottle-text">
        <span class="label">${Ft(e,t)}</span>
        <span class="bottle-level">
          ${Ut(e,i,0)}<small> %</small>
          ${s?Y`<span class="chip ${n?"bad":"warn"} tiny">${Ft(e,n?"empty":"low")}</span>`:Q}
        </span>
        <span class="muted small">
          ${null!==o?Y`${Ut(e,o/1e3,1)} L`:"—"}
          ${null!==a?Y` · ${Ft(e,"days_left",{days:Ut(e,a,0)})}`:Q}
        </span>
        ${null!==l&&l>0?Y`<span class="muted small">+${Ut(e,l,0)} mL</span>`:Q}
      </div>
    </div>`}_renderProbes(){var t,e;const i=this._lang,o=["ph","orp"].filter(t=>this.eid(`${t}_confidence`)||this.eid(`${t}_calibration_due`)),a=null!==(e=null===(t=this.entity("model_confidence"))||void 0===t?void 0:t.state)&&void 0!==e?e:null,s="high"===a?"confidence_high":"medium"===a?"confidence_medium":"low"===a?"confidence_low":"learning"===a?"model_learning":null;return o.length||null!==s?Y`<div class="panel probes">
      ${o.map(t=>{var e;const o=null===(e=this.entity(`${t}_confidence`))||void 0===e?void 0:e.state,a=this.value(`${t}_calibration_due`),s=this.value(`${t}_probe_life`),n="high"===o?"confidence_high":"medium"===o?"confidence_medium":"low"===o?"confidence_low":null;return Y`<div class="probe">
          <span class="chip ${"high"===o?"ok":"medium"===o?"warn":"low"===o?"bad":""}"><span class="dot"></span>${Ft(i,"ph"===t?"probe_ph":"probe_orp")}</span>
          <span class="probe-text">
            ${n?Ft(i,n):"—"}
            ${null!==a?Y`<span class="muted">
                  ·
                  ${a>=0?Ft(i,"recalibrate_in",{days:Ut(i,a,0)}):Y`<span class="warn-text">${Ft(i,"recalibrate_overdue",{days:Ut(i,-a,0)})}</span>`}
                </span>`:Q}
            ${null!==s?Y`<span class="muted"> · ${Ft(i,"life_left",{percent:Ut(i,s,0)})}</span>`:Q}
          </span>
        </div>`})}
      ${null!==s?Y`<div class="probe">
            <span class="chip accent"><span class="dot"></span>${Ft(i,"model")}</span>
            <span class="probe-text">${Ft(i,s)}</span>
          </div>`:Q}
    </div>`:Q}_renderExplanation(){const t=this.entity("explanation");if(!t)return Q;const e=String(t.attributes.text||t.state);return Y`<div class="explanation">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3a9 9 0 0 0-7.800 13.500L3 21l4.700-1.200A9 9 0 1 0 12 3zm-1 5h2v2h-2zm0 4h2v5h-2z" />
      </svg>
      <p>${e}</p>
    </div>`}}ye.properties={...jt.properties,_history:{state:!0},_visible:{state:!0},_detail:{state:!0},_logging:{state:!0},_logValue:{state:!0},_logError:{state:!0},_slow:{state:!0}},ye.styles=[qt,h`
      .logo {
        width: 26px;
        height: 26px;
        flex: none;
        fill: none;
        stroke: var(--pw-accent);
        stroke-width: 1.600;
        stroke-linecap: round;
        stroke-linejoin: round;
        filter: drop-shadow(0 0 6px var(--pw-accent-60));
      }
      .layout {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }
      .layout > * {
        grid-column: 1 / -1;
      }
      .gauges,
      .bottles {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }

      /* Pool */
      .pool {
        position: relative;
        height: 190px;
        border-radius: 18px;
        overflow: hidden;
        border: 1px solid var(--pw-panel-border);
        background: linear-gradient(180deg, rgba(255, 255, 255, 0.03), rgba(0, 0, 0, 0.12));
        --pw-wave: 15s;
      }
      .pool.running {
        --pw-wave: 5.500s;
      }
      .water {
        position: absolute;
        top: 0;
        right: 0;
        bottom: 0;
        left: 0;
        width: 100%;
        height: 100%;
        display: block;
      }
      .wave {
        animation: pw-drift var(--pw-wave) linear infinite;
        will-change: transform;
      }
      .wave.w2 {
        animation-duration: calc(var(--pw-wave) * 1.500);
        animation-direction: reverse;
      }
      .wave.w3 {
        animation-duration: calc(var(--pw-wave) * 0.800);
      }
      @keyframes pw-drift {
        from {
          transform: translateX(0);
        }
        to {
          transform: translateX(-400px);
        }
      }
      .caustics {
        animation: pw-shimmer 7s ease-in-out infinite alternate;
        mix-blend-mode: screen;
      }
      @keyframes pw-shimmer {
        from {
          transform: translateX(-14px);
          opacity: 0.55;
        }
        to {
          transform: translateX(14px);
          opacity: 1;
        }
      }
      .jet {
        opacity: 0.5;
      }
      .streak {
        opacity: 0;
      }
      .running .streak {
        animation: pw-streak 1.400s linear infinite;
      }
      .streak.s1 {
        animation-delay: 0.450s;
      }
      .streak.s2 {
        animation-delay: 0.900s;
      }
      @keyframes pw-streak {
        0% {
          transform: translateX(8px);
          opacity: 0;
        }
        30% {
          opacity: 0.7;
        }
        100% {
          transform: translateX(-70px);
          opacity: 0;
        }
      }
      /* Doses. Only transform and opacity are animated, and only while a
         dose is under way: at rest every dose element has no animation. */
      .dosing.acid {
        --pw-dose: var(--pw-acid-bright);
        --pw-dose-bubble: var(--pw-acid-bubble);
      }
      .dosing.chlorine {
        --pw-dose: var(--pw-chlorine-bright);
        --pw-dose-bubble: var(--pw-chlorine-bubble);
      }
      .bubble {
        fill: var(--pw-dose-bubble);
        stroke: var(--pw-dose);
        stroke-width: 0.800;
        transform-box: fill-box;
        transform-origin: center;
        opacity: 0;
      }
      .dosing.flow .bubble {
        animation: pw-rise 2.600s ease-in infinite;
      }
      .b1 {
        animation-delay: 0.350s;
      }
      .b2 {
        animation-delay: 0.750s;
      }
      .b3 {
        animation-delay: 1.100s;
      }
      .b4 {
        animation-delay: 1.500s;
      }
      .b5 {
        animation-delay: 1.900s;
      }
      .b6 {
        animation-delay: 2.250s;
      }
      @keyframes pw-rise {
        0% {
          transform: translate(0, 0) scale(0.6);
          opacity: 0;
        }
        15% {
          opacity: 0.95;
        }
        100% {
          transform: translate(-22px, -50px) scale(1.300);
          opacity: 0;
        }
      }
      /* Still bubbles (reduced motion, slow device): drawn, not animated. */
      .anim-still .dosing.flow .bubble {
        animation: none;
        opacity: 0.8;
        transform: translate(-10px, -40px);
      }
      .anim-still .dosing.flow .b1,
      .anim-still .dosing.flow .b4 {
        transform: translate(-16px, -62px);
      }
      .anim-still .dosing.flow .b2,
      .anim-still .dosing.flow .b5 {
        transform: translate(-4px, -22px);
      }
      /* The doser of the full animation: a peristaltic head whose rollers
         turn, drops down its tube and a short trail where it enters. */
      .doser {
        opacity: 0.5;
        transition: opacity 0.4s ease;
      }
      .dosing.on .doser {
        opacity: 1;
      }
      .tube {
        fill: none;
        stroke: rgba(255, 255, 255, 0.3);
        stroke-width: 2.200;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      .halo {
        fill: var(--pw-dose);
        opacity: 0.1;
      }
      .head {
        fill: rgba(4, 20, 36, 0.6);
        stroke: var(--pw-dose);
        stroke-width: 1.300;
      }
      .roller {
        fill: var(--pw-dose);
      }
      .dosing.on .rotor {
        animation: pw-spin 1.800s linear infinite;
      }
      .drop {
        fill: var(--pw-dose);
        opacity: 0;
      }
      .dosing.on .drop {
        animation: pw-drop 1.500s linear infinite;
      }
      .drop.d1 {
        animation-delay: 0.300s;
      }
      .drop.d2 {
        animation-delay: 0.600s;
      }
      .drop.d3 {
        animation-delay: 0.900s;
      }
      .drop.d4 {
        animation-delay: 1.200s;
      }
      @keyframes pw-drop {
        0% {
          transform: translateY(0);
          opacity: 0;
        }
        12% {
          opacity: 1;
        }
        88% {
          opacity: 1;
        }
        100% {
          transform: translateY(46px);
          opacity: 0;
        }
      }
      .trail {
        fill: var(--pw-dose);
        opacity: 0;
        transform-box: fill-box;
        transform-origin: right center;
      }
      .dosing.flow .trail {
        animation: pw-trail 1.800s ease-out infinite;
      }
      @keyframes pw-trail {
        0% {
          transform: scaleX(0.1);
          opacity: 0;
        }
        25% {
          opacity: 0.8;
        }
        100% {
          transform: scaleX(1);
          opacity: 0;
        }
      }
      /* Off screen or in a background tab nothing moves. As specific as
         the rules that start the dose animations, and after them. */
      .paused .wave,
      .paused .caustics,
      .paused .streak,
      .paused .alarm-icon,
      .paused .spin,
      .paused .dosing .bubble,
      .paused .dosing .rotor,
      .paused .dosing .drop,
      .paused .dosing .trail {
        animation-play-state: paused;
      }
      .pool-overlay {
        position: absolute;
        top: 0;
        right: 0;
        bottom: 0;
        left: 0;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        padding: 12px 14px;
        color: #fff;
      }
      .temps {
        text-shadow: 0 2px 14px rgba(0, 20, 40, 0.55);
      }
      :host([theme="auto"]) .temps {
        color: var(--pw-text);
        text-shadow: none;
      }
      .water-temp {
        display: flex;
        align-items: baseline;
        gap: 4px;
        line-height: 1;
      }
      .big {
        font-size: 46px;
        font-weight: 700;
        letter-spacing: -0.02em;
        font-variant-numeric: tabular-nums;
      }
      .unit {
        font-size: 20px;
        font-weight: 500;
        opacity: 0.85;
      }
      .sub {
        margin-top: 4px;
        font-size: 13px;
        font-weight: 500;
        opacity: 0.92;
      }
      .sep {
        margin: 0 6px;
        opacity: 0.6;
      }
      .warn-text {
        color: var(--pw-warn);
      }
      .note-text {
        opacity: 0.75;
      }
      .water-temp.raw {
        opacity: 0.55;
      }
      .bad-text {
        color: var(--pw-bad);
      }
      .pool-actions {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .pool-actions .chip {
        background: rgba(4, 20, 36, 0.5);
        border-color: rgba(255, 255, 255, 0.16);
        color: #fff;
        -webkit-backdrop-filter: blur(6px);
        backdrop-filter: blur(6px);
      }
      .pool-actions .chip.accent {
        color: #b9f6ff;
      }
      .chip.pill {
        font: inherit;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .chip.dose.acid {
        color: var(--pw-acid-bright);
      }
      .chip.dose.chlorine {
        color: var(--pw-chlorine-bright);
      }
      .pool-actions .chip.last {
        color: rgba(234, 247, 255, 0.78);
      }
      .chip.last b {
        font-weight: 650;
        color: #fff;
      }
      .pool-actions .chip.bad {
        color: #fecdd3;
        background: rgba(110, 14, 32, 0.62);
        border-color: rgba(251, 113, 133, 0.7);
      }
      .dose-detail {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 10px;
        width: fit-content;
        max-width: 100%;
        box-sizing: border-box;
        margin-bottom: 6px;
        padding: 5px 10px;
        border-radius: 12px;
        font-size: 11.500px;
        color: #fff;
        background: rgba(4, 20, 36, 0.66);
        border: 1px solid rgba(255, 255, 255, 0.16);
      }
      .dose-detail.acid b {
        color: var(--pw-acid-bright);
      }
      .dose-detail.chlorine b {
        color: var(--pw-chlorine-bright);
      }
      .dose-detail i {
        font-style: normal;
        opacity: 0.7;
      }
      .weather {
        display: flex;
        align-items: center;
        margin-top: 3px;
        font-size: 12px;
        font-weight: 500;
        opacity: 0.85;
      }
      .weather svg {
        width: 16px;
        height: 16px;
        margin-right: 6px;
        flex: none;
        fill: none;
        stroke: currentColor;
        stroke-width: 1.600;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      .weather .sep {
        margin: 0 2px;
      }
      .fan {
        width: 15px;
        height: 15px;
        fill: currentColor;
      }
      .fan.spin {
        animation: pw-spin 1.600s linear infinite;
      }
      @keyframes pw-spin {
        to {
          transform: rotate(360deg);
        }
      }
      .boost {
        margin-left: auto;
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 8px 14px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.28);
        background: linear-gradient(135deg, rgba(94, 234, 255, 0.3), rgba(59, 130, 246, 0.34));
        color: #fff;
        font: inherit;
        font-size: 13px;
        font-weight: 650;
        cursor: pointer;
        -webkit-backdrop-filter: blur(6px);
        backdrop-filter: blur(6px);
        box-shadow: 0 4px 18px rgba(0, 180, 255, 0.25);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        text-align: left;
      }
      .boost:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 22px rgba(0, 200, 255, 0.4);
      }
      .boost:disabled {
        opacity: 0.5;
        cursor: default;
      }
      .boost.active {
        background: linear-gradient(135deg, rgba(251, 191, 36, 0.5), rgba(249, 115, 22, 0.5));
        box-shadow: 0 4px 18px rgba(251, 146, 60, 0.35);
      }
      .boost svg {
        width: 16px;
        height: 16px;
        fill: currentColor;
        flex: none;
      }
      .boost small {
        display: block;
        font-size: 11px;
        font-weight: 500;
        opacity: 0.85;
      }

      /* Gauges */
      .gauge {
        display: flex;
        flex-direction: column;
        gap: 4px;
        --pw-level: var(--pw-muted);
      }
      .gauge.acid {
        --pw-product: var(--pw-acid);
        --pw-product-text: var(--pw-acid-text);
      }
      .gauge.chlorine {
        --pw-product: var(--pw-chlorine);
        --pw-product-text: var(--pw-chlorine-text);
      }
      .gauge .gauge-top .label {
        color: var(--pw-product-text);
      }
      .gauge-name {
        display: inline-flex;
        align-items: center;
        gap: 5px;
      }
      .gauge-name .alarm-icon,
      .gauge-status .alarm-icon {
        color: var(--pw-bad);
        width: 13px;
        height: 13px;
      }
      .gauge.ok {
        --pw-level: var(--pw-ok);
      }
      .gauge.warn {
        --pw-level: var(--pw-warn);
      }
      .gauge.bad {
        --pw-level: var(--pw-bad);
      }
      .gauge-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        min-height: 18px;
      }
      .trend {
        display: inline-flex;
        align-items: center;
        gap: 3px;
        font-size: 12px;
        font-weight: 600;
        color: var(--pw-muted);
        font-variant-numeric: tabular-nums;
      }
      .trend svg {
        width: 14px;
        height: 14px;
        fill: none;
        stroke: var(--pw-product-text);
        stroke-width: 2.400;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      .dial {
        width: 100%;
        max-width: 190px;
        align-self: center;
        display: block;
        overflow: visible;
      }
      .track {
        fill: none;
        stroke: var(--pw-faint);
        stroke-width: 7;
        stroke-linecap: round;
      }
      .band {
        fill: none;
        stroke: var(--pw-ok);
        stroke-width: 7;
        stroke-linecap: round;
        opacity: 0.85;
        filter: drop-shadow(0 0 4px var(--pw-ok-70));
      }
      .setpoint {
        stroke: var(--pw-text);
        stroke-width: 1.800;
        stroke-linecap: round;
        opacity: 0.9;
      }
      .marker {
        fill: #fff;
        stroke: var(--pw-level);
        stroke-width: 2.500;
      }
      .marker-glow {
        fill: var(--pw-level);
        opacity: 0.3;
      }
      .reading {
        fill: var(--pw-text);
        font-size: 25px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.02em;
      }
      .invalid .reading {
        opacity: 0.6;
      }
      /* A raw reading, not validated: grey, and the band is not coloured. */
      .flag {
        font-size: 11px;
        font-weight: 600;
        color: var(--pw-muted);
        white-space: nowrap;
        padding: 1px 7px;
        border-radius: 999px;
        border: 1px solid var(--pw-panel-border);
        background: var(--pw-panel);
      }
      .raw .band {
        stroke: var(--pw-muted);
        opacity: 0.35;
        filter: none;
      }
      .raw .marker {
        fill: var(--pw-muted);
        stroke: var(--pw-muted);
        opacity: 0.55;
      }
      .raw .marker-glow {
        opacity: 0;
      }
      .raw .reading {
        fill: var(--pw-muted);
        opacity: 1;
      }
      .reading-unit {
        fill: var(--pw-muted);
        font-size: 8.500px;
        font-weight: 600;
        letter-spacing: 0.04em;
      }
      .spark {
        width: 100%;
        height: 34px;
        display: block;
      }
      .spark-band {
        fill: var(--pw-ok);
        opacity: 0.12;
      }
      .spark-area {
        fill: var(--pw-product);
        opacity: 0.12;
      }
      .spark-line {
        fill: none;
        stroke: var(--pw-product-text);
        stroke-width: 1.600;
        vector-effect: non-scaling-stroke;
        stroke-linejoin: round;
      }
      .gauge-status {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 12px;
        color: var(--pw-muted);
        min-width: 0;
      }
      .ellipsis {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .swatch {
        width: 8px;
        height: 8px;
        border-radius: 3px;
        flex: none;
      }
      .swatch.acid {
        background: var(--pw-acid);
      }
      .swatch.chlorine {
        background: var(--pw-chlorine);
      }

      /* A product dosed by hand */
      .manual {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 6px;
        margin-top: 2px;
        padding-top: 8px;
        border-top: 1px solid var(--pw-panel-border);
        font-size: 12px;
        min-width: 0;
      }
      .suggest b {
        display: block;
        font-weight: 650;
        font-size: 12.500px;
      }
      .suggest small {
        display: block;
        color: var(--pw-muted);
        font-size: 11px;
      }
      .small-button {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font: inherit;
        font-size: 12px;
        font-weight: 600;
        padding: 4px 11px;
        border-radius: 999px;
        border: 1px solid var(--pw-panel-border);
        background: var(--pw-panel);
        color: var(--pw-text);
        cursor: pointer;
      }
      .small-button svg {
        width: 14px;
        height: 14px;
        fill: var(--pw-product-text);
      }
      .small-button.primary {
        border-color: var(--pw-accent-40);
        color: var(--pw-accent);
      }
      .log {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        margin: 0;
      }
      .log label {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        width: 100%;
      }
      .log input {
        width: 6em;
        font: inherit;
        font-size: 13px;
        padding: 4px 8px;
        border-radius: 8px;
        border: 1px solid var(--pw-panel-border);
        background: var(--pw-panel);
        color: var(--pw-text);
      }

      /* Timeline */
      .row-head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 8px;
        margin-bottom: 10px;
        flex-wrap: wrap;
      }
      .hours {
        font-size: 13px;
        font-variant-numeric: tabular-nums;
      }
      .bar-wrap {
        position: relative;
        height: 30px;
      }
      .bar {
        width: 100%;
        height: 100%;
        display: block;
        border-radius: 8px;
      }
      .bar-track {
        fill: var(--pw-faint);
        opacity: 0.6;
      }
      .slot.done {
        fill: var(--pw-accent);
        filter: drop-shadow(0 0 3px var(--pw-accent-60));
      }
      .slot.solar {
        fill: var(--pw-solar);
        opacity: 0.75;
      }
      .slot.grid {
        fill: var(--pw-grid);
        opacity: 0.8;
      }
      .slot.pending {
        color: var(--pw-muted);
        fill: url(#pw-hatch);
        opacity: 0.6;
      }
      .mark {
        position: absolute;
        top: -4px;
        bottom: -4px;
        width: 0;
      }
      .mark span {
        position: absolute;
        top: 0;
        bottom: 0;
        left: -1px;
        width: 2px;
        border-radius: 2px;
      }
      .mark.now span {
        background: var(--pw-text);
        box-shadow: 0 0 8px var(--pw-text);
      }
      .mark.now::before {
        content: "";
        position: absolute;
        top: -3px;
        left: -4px;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--pw-text);
      }
      .mark.deadline span {
        background: repeating-linear-gradient(
          to bottom,
          var(--pw-bad) 0 4px,
          transparent 4px 7px
        );
      }
      .ticks {
        position: relative;
        height: 16px;
        margin-top: 4px;
        font-size: 10px;
        color: var(--pw-muted);
        font-variant-numeric: tabular-nums;
      }
      .ticks span {
        position: absolute;
        transform: translateX(-50%);
      }
      .ticks span:first-child {
        transform: none;
      }
      .ticks span:last-child {
        transform: translateX(-100%);
      }
      .legend {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 14px;
        margin-top: 6px;
        font-size: 11.500px;
        color: var(--pw-muted);
      }
      .legend span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
      }
      .key {
        width: 10px;
        height: 10px;
        border-radius: 3px;
        display: inline-block;
      }
      .key.done {
        background: var(--pw-accent);
      }
      .key.solar {
        background: var(--pw-solar);
      }
      .key.grid {
        background: var(--pw-grid);
      }
      .key.pending {
        background: repeating-linear-gradient(
          45deg,
          var(--pw-muted) 0 2px,
          transparent 2px 4px
        );
      }
      .key.deadline {
        width: 2px;
        background: var(--pw-bad);
      }

      /* Bottles */
      .bottle {
        display: flex;
        align-items: center;
        gap: 12px;
        --pw-product: var(--pw-acid);
        --pw-product-line: var(--pw-product);
      }
      .bottle.chlorine {
        --pw-product: var(--pw-chlorine);
      }
      @supports (color: color-mix(in srgb, red 50%, blue)) {
        .bottle {
          --pw-product-line: color-mix(in srgb, var(--pw-product) 70%, var(--pw-text));
        }
      }
      .bottle svg {
        width: 34px;
        height: 56px;
        flex: none;
      }
      .bottle-bg {
        fill: var(--pw-faint);
        opacity: 0.5;
      }
      .bottles.single {
        grid-template-columns: 1fr;
      }
      .bottle-fill {
        fill: var(--pw-product);
        opacity: 0.85;
        transform-box: fill-box;
        transform-origin: center bottom;
        transition: transform 0.6s ease;
      }
      .bottle.low .bottle-fill {
        fill: var(--pw-warn);
      }
      .bottle-outline {
        fill: none;
        stroke: var(--pw-product-line);
        stroke-width: 1.500;
        stroke-linejoin: round;
      }
      .bottle-text {
        display: flex;
        flex-direction: column;
        gap: 1px;
        min-width: 0;
      }
      .bottle-level {
        font-size: 22px;
        font-weight: 700;
        line-height: 1.150;
        font-variant-numeric: tabular-nums;
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
      }
      .bottle-level small {
        font-size: 12px;
        font-weight: 500;
        color: var(--pw-muted);
        margin-left: -3px;
      }
      .small {
        font-size: 12px;
      }
      .chip.tiny {
        padding: 1px 7px;
        font-size: 10.500px;
      }

      /* Probes */
      .probes {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }
      .probe {
        display: flex;
        align-items: center;
        gap: 10px;
        min-width: 0;
        flex-wrap: wrap;
      }
      .probe-text {
        font-size: 12.500px;
        min-width: 0;
      }

      /* Explanation */
      .explanation {
        display: flex;
        gap: 10px;
        align-items: flex-start;
        padding: 12px 14px;
        border-radius: 16px;
        background: linear-gradient(
          135deg,
          var(--pw-accent-12),
          var(--pw-accent-4)
        );
        border: 1px solid var(--pw-accent-25);
      }
      .explanation svg {
        width: 18px;
        height: 18px;
        flex: none;
        margin-top: 1px;
        fill: var(--pw-accent);
      }
      .explanation p {
        margin: 0;
        font-size: 13.500px;
        line-height: 1.450;
      }

      /* Wide: the pool on the left, the rest beside and below it. */
      ${It("(min-width: 620px)","pw-wide",[[".pool","grid-column:1;height:auto;min-height:230px"],[".gauges","grid-column:2"],[".bottles","grid-column:1"],[".probes","grid-column:2"],[".big","font-size:54px"]])}
      ${It("(max-width: 380px)","pw-narrow",[["ha-card","padding:12px"],[".bottles","grid-template-columns:1fr"],[".big","font-size:38px"],[".pool","height:170px"],[".reading","font-size:23px"],[".boost span small","display:none"]])}
      /* Without the blur behind them, the chips over the water need more body. */
      @supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
        .pool-actions .chip {
          background: rgba(4, 20, 36, 0.78);
        }
        .boost {
          background: linear-gradient(135deg, rgba(40, 150, 190, 0.85), rgba(40, 96, 200, 0.85));
        }
        .boost.active {
          background: linear-gradient(135deg, rgba(214, 150, 20, 0.9), rgba(214, 96, 20, 0.9));
        }
      }
      ${Vt([[".water-temp > * + *","left",4],[".pool-actions > * + *:not(.boost)","left",8],[".boost > * + *","left",8],[".gauge > * + *","top",4],[".trend svg","right",3],[".gauge-status > * + *","left",6],[".legend > span","right",14],[".legend span > i","right",5],[".bottle > * + *","left",12],[".bottle-level > .chip","left",6],[".probes > * + *","top",8],[".probe > * + *","left",10],[".explanation > * + *","left",10],[".gauge-name > * + *","left",5],[".manual > * + *","top",6],[".log > * + *","left",6],[".log label > * + *","left",6],[".small-button > svg","right",4],[".dose-detail > * + *","left",10]])}
      @media (prefers-reduced-motion: reduce) {
        .wave,
        .caustics,
        .streak,
        .bubble,
        .spin {
          animation: none !important;
        }
        .rotor,
        .drop,
        .trail {
          animation: none !important;
        }
        .dosing.flow .bubble {
          opacity: 0.8;
          transform: translate(-10px, -40px);
        }
        .dosing.flow .b1,
        .dosing.flow .b4 {
          transform: translate(-16px, -62px);
        }
        .dosing.flow .b2,
        .dosing.flow .b5 {
          transform: translate(-4px, -22px);
        }
        .boost,
        .doser,
        .bottle-fill {
          transition: none;
        }
      }
    `];const ke=[["poolwise-card",ye],["poolwise-chart-card",te],["poolwise-card-editor",class extends ne{constructor(){super(...arguments),this.sections=ee,this.withRange=!1,this.withDosing=!0}}],["poolwise-chart-card-editor",class extends ne{constructor(){super(...arguments),this.sections=oe,this.withRange=!0}}]];for(const[t,e]of ke)customElements.get(t)||customElements.define(t,e);const Me=window;Me.customCards=Me.customCards||[];const Ae=(document.documentElement.lang||navigator.language||"").toLowerCase().startsWith("es"),Se=[{type:"poolwise-card",name:"PoolWise",description:Ae?"La piscina de un vistazo: agua, pH, ORP, plan de filtrado, garrafas y sondas.":"The pool at a glance: water, pH, ORP, filtration plan, bottles and probes.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"},{type:"poolwise-chart-card",name:Ae?"Gráficas de PoolWise":"PoolWise charts",description:Ae?"pH, ORP, temperatura, producto dosificado y horas de filtrado a lo largo del tiempo.":"pH, ORP, temperature, product dosed and filtration hours over time.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"}];for(const t of Se)Me.customCards.some(e=>e.type===t.type)||Me.customCards.push(t);
