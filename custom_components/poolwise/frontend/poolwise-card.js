var t,e,i,o,a,s;const n=globalThis,r=n.ShadowRoot&&(void 0===n.ShadyCSS||n.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,l=Symbol(),d=new WeakMap;let p=class{constructor(t,e,i){if(this._$cssResult$=!0,i!==l)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o;const e=this.t;if(r&&void 0===t){const i=void 0!==e&&1===e.length;i&&(t=d.get(e)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),i&&d.set(e,t))}return t}toString(){return this.cssText}};const c=t=>new p("string"==typeof t?t:t+"",void 0,l),h=(t,...e)=>{const i=1===t.length?t[0]:e.reduce((e,i,o)=>e+(t=>{if(!0===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+t[o+1],t[0]);return new p(i,t,l)},u=r?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const i of t.cssRules)e+=i.cssText;return c(e)})(t):t,{is:g,defineProperty:m,getOwnPropertyDescriptor:_,getOwnPropertyNames:f,getOwnPropertySymbols:b,getPrototypeOf:v}=Object,w=globalThis,$=w.trustedTypes,x=$?$.emptyScript:"",y=w.reactiveElementPolyfillSupport,k=(t,e)=>t,S={toAttribute(t,e){switch(e){case Boolean:t=t?x:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t)}return t},fromAttribute(t,e){let i=t;switch(e){case Boolean:i=null!==t;break;case Number:i=null===t?null:Number(t);break;case Object:case Array:try{i=JSON.parse(t)}catch(t){i=null}}return i}},A=(t,e)=>!g(t,e),M={attribute:!0,type:String,converter:S,reflect:!1,useDefault:!1,hasChanged:A};null!==(t=Symbol.metadata)&&void 0!==t||(Symbol.metadata=Symbol("metadata")),null!==(e=w.litPropertyMetadata)&&void 0!==e||(w.litPropertyMetadata=new WeakMap);let P=class extends HTMLElement{static addInitializer(t){var e;this._$Ei(),(null!==(e=this.l)&&void 0!==e?e:this.l=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=M){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){const i=Symbol(),o=this.getPropertyDescriptor(t,i,e);void 0!==o&&m(this.prototype,t,o)}}static getPropertyDescriptor(t,e,i){var o;const{get:a,set:s}=null!==(o=_(this.prototype,t))&&void 0!==o?o:{get(){return this[e]},set(t){this[e]=t}};return{get:a,set(e){const o=null==a?void 0:a.call(this);null==s||s.call(this,e),this.requestUpdate(t,o,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){var e;return null!==(e=this.elementProperties.get(t))&&void 0!==e?e:M}static _$Ei(){if(this.hasOwnProperty(k("elementProperties")))return;const t=v(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(k("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(k("properties"))){const t=this.properties,e=[...f(t),...b(t)];for(const i of e)this.createProperty(i,t[i])}const t=this[Symbol.metadata];if(null!==t){const e=litPropertyMetadata.get(t);if(void 0!==e)for(const[t,i]of e)this.elementProperties.set(t,i)}this._$Eh=new Map;for(const[t,e]of this.elementProperties){const i=this._$Eu(t,e);void 0!==i&&this._$Eh.set(i,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const e=[];if(Array.isArray(t)){const i=new Set(t.flat(1/0).reverse());for(const t of i)e.unshift(u(t))}else void 0!==t&&e.push(u(t));return e}static _$Eu(t,e){const i=e.attribute;return!1===i?void 0:"string"==typeof i?i:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){var t;this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),null===(t=this.constructor.l)||void 0===t||t.forEach(t=>t(this))}addController(t){var e,i;(null!==(e=this._$EO)&&void 0!==e?e:this._$EO=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&(null===(i=t.hostConnected)||void 0===i||i.call(t))}removeController(t){var e;null===(e=this._$EO)||void 0===e||e.delete(t)}_$E_(){const t=new Map,e=this.constructor.elementProperties;for(const i of e.keys())this.hasOwnProperty(i)&&(t.set(i,this[i]),delete this[i]);t.size>0&&(this._$Ep=t)}createRenderRoot(){var t;const e=null!==(t=this.shadowRoot)&&void 0!==t?t:this.attachShadow(this.constructor.shadowRootOptions);return((t,e)=>{if(r)t.adoptedStyleSheets=e.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const i of e){const e=document.createElement("style"),o=n.litNonce;void 0!==o&&e.setAttribute("nonce",o),e.textContent=i.cssText,t.appendChild(e)}})(e,this.constructor.elementStyles),e}connectedCallback(){var t,e;null!==(t=this.renderRoot)&&void 0!==t||(this.renderRoot=this.createRenderRoot()),this.enableUpdating(!0),null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostConnected)||void 0===e?void 0:e.call(t)})}enableUpdating(t){}disconnectedCallback(){var t;null===(t=this._$EO)||void 0===t||t.forEach(t=>{var e;return null===(e=t.hostDisconnected)||void 0===e?void 0:e.call(t)})}attributeChangedCallback(t,e,i){this._$AK(t,i)}_$ET(t,e){var i;const o=this.constructor.elementProperties.get(t),a=this.constructor._$Eu(t,o);if(void 0!==a&&!0===o.reflect){const s=(void 0!==(null===(i=o.converter)||void 0===i?void 0:i.toAttribute)?o.converter:S).toAttribute(e,o.type);this._$Em=t,null==s?this.removeAttribute(a):this.setAttribute(a,s),this._$Em=null}}_$AK(t,e){var i,o,a;const s=this.constructor,n=s._$Eh.get(t);if(void 0!==n&&this._$Em!==n){const t=s.getPropertyOptions(n),r="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==(null===(i=t.converter)||void 0===i?void 0:i.fromAttribute)?t.converter:S;this._$Em=n;const l=r.fromAttribute(e,t.type);this[n]=null!==(a=null!=l?l:null===(o=this._$Ej)||void 0===o?void 0:o.get(n))&&void 0!==a?a:l,this._$Em=null}}requestUpdate(t,e,i,o=!1,a){var s,n;if(void 0!==t){const r=this.constructor;if(!1===o&&(a=this[t]),null!=i||(i=r.getPropertyOptions(t)),!((null!==(s=i.hasChanged)&&void 0!==s?s:A)(a,e)||i.useDefault&&i.reflect&&a===(null===(n=this._$Ej)||void 0===n?void 0:n.get(t))&&!this.hasAttribute(r._$Eu(t,i))))return;this.C(t,e,i)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(t,e,{useDefault:i,reflect:o,wrapped:a},s){var n,r,l;i&&!(null!==(n=this._$Ej)&&void 0!==n?n:this._$Ej=new Map).has(t)&&(this._$Ej.set(t,null!==(r=null!=s?s:e)&&void 0!==r?r:this[t]),!0!==a||void 0!==s)||(this._$AL.has(t)||(this.hasUpdated||i||(e=void 0),this._$AL.set(t,e)),!0===o&&this._$Em!==t&&(null!==(l=this._$Eq)&&void 0!==l?l:this._$Eq=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){var t,e;if(!this.isUpdatePending)return;if(!this.hasUpdated){if(null!==(t=this.renderRoot)&&void 0!==t||(this.renderRoot=this.createRenderRoot()),this._$Ep){for(const[t,e]of this._$Ep)this[t]=e;this._$Ep=void 0}const e=this.constructor.elementProperties;if(e.size>0)for(const[t,i]of e){const{wrapped:e}=i,o=this[t];!0!==e||this._$AL.has(t)||void 0===o||this.C(t,void 0,i,o)}}let i=!1;const o=this._$AL;try{i=this.shouldUpdate(o),i?(this.willUpdate(o),null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostUpdate)||void 0===e?void 0:e.call(t)}),this.update(o)):this._$EM()}catch(o){throw i=!1,this._$EM(),o}i&&this._$AE(o)}willUpdate(t){}_$AE(t){var e;null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostUpdated)||void 0===e?void 0:e.call(t)}),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&(this._$Eq=this._$Eq.forEach(t=>this._$ET(t,this[t]))),this._$EM()}updated(t){}firstUpdated(t){}};P.elementStyles=[],P.shadowRootOptions={mode:"open"},P[k("elementProperties")]=new Map,P[k("finalized")]=new Map,null==y||y({ReactiveElement:P}),(null!==(i=w.reactiveElementVersions)&&void 0!==i?i:w.reactiveElementVersions=[]).push("2.1.2");const C=globalThis,E=t=>t,z=C.trustedTypes,H=z?z.createPolicy("lit-html",{createHTML:t=>t}):void 0,L="$lit$",D=`lit$${Math.random().toFixed(9).slice(2)}$`,T="?"+D,N=`<${T}>`,q=document,F=()=>q.createComment(""),O=t=>null===t||"object"!=typeof t&&"function"!=typeof t,R=Array.isArray,B="[ \t\n\f\r]",j=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,U=/-->/g,W=/>/g,I=RegExp(`>|${B}(?:([^\\s"'>=/]+)(${B}*=${B}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),V=/'/g,G=/"/g,X=/^(?:script|style|textarea|title)$/i,Y=t=>(e,...i)=>({_$litType$:t,strings:e,values:i}),Z=Y(1),K=Y(2),J=Symbol.for("lit-noChange"),Q=Symbol.for("lit-nothing"),tt=new WeakMap,et=q.createTreeWalker(q,129);function it(t,e){if(!R(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==H?H.createHTML(e):e}const ot=(t,e)=>{const i=t.length-1,o=[];let a,s=2===e?"<svg>":3===e?"<math>":"",n=j;for(let e=0;e<i;e++){const i=t[e];let r,l,d=-1,p=0;for(;p<i.length&&(n.lastIndex=p,l=n.exec(i),null!==l);)p=n.lastIndex,n===j?"!--"===l[1]?n=U:void 0!==l[1]?n=W:void 0!==l[2]?(X.test(l[2])&&(a=RegExp("</"+l[2],"g")),n=I):void 0!==l[3]&&(n=I):n===I?">"===l[0]?(n=null!=a?a:j,d=-1):void 0===l[1]?d=-2:(d=n.lastIndex-l[2].length,r=l[1],n=void 0===l[3]?I:'"'===l[3]?G:V):n===G||n===V?n=I:n===U||n===W?n=j:(n=I,a=void 0);const c=n===I&&t[e+1].startsWith("/>")?" ":"";s+=n===j?i+N:d>=0?(o.push(r),i.slice(0,d)+L+i.slice(d)+D+c):i+D+(-2===d?e:c)}return[it(t,s+(t[i]||"<?>")+(2===e?"</svg>":3===e?"</math>":"")),o]};class at{constructor({strings:t,_$litType$:e},i){let o;this.parts=[];let a=0,s=0;const n=t.length-1,r=this.parts,[l,d]=ot(t,e);if(this.el=at.createElement(l,i),et.currentNode=this.el.content,2===e||3===e){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes)}for(;null!==(o=et.nextNode())&&r.length<n;){if(1===o.nodeType){if(o.hasAttributes())for(const t of o.getAttributeNames())if(t.endsWith(L)){const e=d[s++],i=o.getAttribute(t).split(D),n=/([.?@])?(.*)/.exec(e);r.push({type:1,index:a,name:n[2],strings:i,ctor:"."===n[1]?dt:"?"===n[1]?pt:"@"===n[1]?ct:lt}),o.removeAttribute(t)}else t.startsWith(D)&&(r.push({type:6,index:a}),o.removeAttribute(t));if(X.test(o.tagName)){const t=o.textContent.split(D),e=t.length-1;if(e>0){o.textContent=z?z.emptyScript:"";for(let i=0;i<e;i++)o.append(t[i],F()),et.nextNode(),r.push({type:2,index:++a});o.append(t[e],F())}}}else if(8===o.nodeType)if(o.data===T)r.push({type:2,index:a});else{let t=-1;for(;-1!==(t=o.data.indexOf(D,t+1));)r.push({type:7,index:a}),t+=D.length-1}a++}}static createElement(t,e){const i=q.createElement("template");return i.innerHTML=t,i}}function st(t,e,i=t,o){var a,s,n;if(e===J)return e;let r=void 0!==o?null===(a=i._$Co)||void 0===a?void 0:a[o]:i._$Cl;const l=O(e)?void 0:e._$litDirective$;return(null==r?void 0:r.constructor)!==l&&(null===(s=null==r?void 0:r._$AO)||void 0===s||s.call(r,!1),void 0===l?r=void 0:(r=new l(t),r._$AT(t,i,o)),void 0!==o?(null!==(n=i._$Co)&&void 0!==n?n:i._$Co=[])[o]=r:i._$Cl=r),void 0!==r&&(e=st(t,r._$AS(t,e.values),r,o)),e}class nt{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){var e;const{el:{content:i},parts:o}=this._$AD,a=(null!==(e=null==t?void 0:t.creationScope)&&void 0!==e?e:q).importNode(i,!0);et.currentNode=a;let s=et.nextNode(),n=0,r=0,l=o[0];for(;void 0!==l;){if(n===l.index){let e;2===l.type?e=new rt(s,s.nextSibling,this,t):1===l.type?e=new l.ctor(s,l.name,l.strings,this,t):6===l.type&&(e=new ht(s,this,t)),this._$AV.push(e),l=o[++r]}n!==(null==l?void 0:l.index)&&(s=et.nextNode(),n++)}return et.currentNode=q,a}p(t){let e=0;for(const i of this._$AV)void 0!==i&&(void 0!==i.strings?(i._$AI(t,i,e),e+=i.strings.length-2):i._$AI(t[e])),e++}}class rt{get _$AU(){var t,e;return null!==(e=null===(t=this._$AM)||void 0===t?void 0:t._$AU)&&void 0!==e?e:this._$Cv}constructor(t,e,i,o){var a;this.type=2,this._$AH=Q,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=i,this.options=o,this._$Cv=null===(a=null==o?void 0:o.isConnected)||void 0===a||a}get parentNode(){let t=this._$AA.parentNode;const e=this._$AM;return void 0!==e&&11===(null==t?void 0:t.nodeType)&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=st(this,t,e),O(t)?t===Q||null==t||""===t?(this._$AH!==Q&&this._$AR(),this._$AH=Q):t!==this._$AH&&t!==J&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):(t=>R(t)||"function"==typeof(null==t?void 0:t[Symbol.iterator]))(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==Q&&O(this._$AH)?this._$AA.nextSibling.data=t:this.T(q.createTextNode(t)),this._$AH=t}$(t){var e;const{values:i,_$litType$:o}=t,a="number"==typeof o?this._$AC(t):(void 0===o.el&&(o.el=at.createElement(it(o.h,o.h[0]),this.options)),o);if((null===(e=this._$AH)||void 0===e?void 0:e._$AD)===a)this._$AH.p(i);else{const t=new nt(a,this),e=t.u(this.options);t.p(i),this.T(e),this._$AH=t}}_$AC(t){let e=tt.get(t.strings);return void 0===e&&tt.set(t.strings,e=new at(t)),e}k(t){R(this._$AH)||(this._$AH=[],this._$AR());const e=this._$AH;let i,o=0;for(const a of t)o===e.length?e.push(i=new rt(this.O(F()),this.O(F()),this,this.options)):i=e[o],i._$AI(a),o++;o<e.length&&(this._$AR(i&&i._$AB.nextSibling,o),e.length=o)}_$AR(t=this._$AA.nextSibling,e){var i;for(null===(i=this._$AP)||void 0===i||i.call(this,!1,!0,e);t!==this._$AB;){const e=E(t).nextSibling;E(t).remove(),t=e}}setConnected(t){var e;void 0===this._$AM&&(this._$Cv=t,null===(e=this._$AP)||void 0===e||e.call(this,t))}}class lt{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,i,o,a){this.type=1,this._$AH=Q,this._$AN=void 0,this.element=t,this.name=e,this._$AM=o,this.options=a,i.length>2||""!==i[0]||""!==i[1]?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=Q}_$AI(t,e=this,i,o){const a=this.strings;let s=!1;if(void 0===a)t=st(this,t,e,0),s=!O(t)||t!==this._$AH&&t!==J,s&&(this._$AH=t);else{const o=t;let n,r;for(t=a[0],n=0;n<a.length-1;n++)r=st(this,o[i+n],e,n),r===J&&(r=this._$AH[n]),s||(s=!O(r)||r!==this._$AH[n]),r===Q?t=Q:t!==Q&&(t+=(null!=r?r:"")+a[n+1]),this._$AH[n]=r}s&&!o&&this.j(t)}j(t){t===Q?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,null!=t?t:"")}}class dt extends lt{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===Q?void 0:t}}class pt extends lt{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==Q)}}class ct extends lt{constructor(t,e,i,o,a){super(t,e,i,o,a),this.type=5}_$AI(t,e=this){var i;if((t=null!==(i=st(this,t,e,0))&&void 0!==i?i:Q)===J)return;const o=this._$AH,a=t===Q&&o!==Q||t.capture!==o.capture||t.once!==o.once||t.passive!==o.passive,s=t!==Q&&(o===Q||a);a&&this.element.removeEventListener(this.name,this,o),s&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){var e,i;"function"==typeof this._$AH?this._$AH.call(null!==(i=null===(e=this.options)||void 0===e?void 0:e.host)&&void 0!==i?i:this.element,t):this._$AH.handleEvent(t)}}class ht{constructor(t,e,i){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(t){st(this,t)}}const ut=C.litHtmlPolyfillSupport;null==ut||ut(at,rt),(null!==(o=C.litHtmlVersions)&&void 0!==o?o:C.litHtmlVersions=[]).push("3.3.3");const gt=globalThis;class mt extends P{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){var t,e;const i=super.createRenderRoot();return null!==(t=(e=this.renderOptions).renderBefore)&&void 0!==t||(e.renderBefore=i.firstChild),i}update(t){const e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=((t,e,i)=>{var o,a;const s=null!==(o=null==i?void 0:i.renderBefore)&&void 0!==o?o:e;let n=s._$litPart$;if(void 0===n){const t=null!==(a=null==i?void 0:i.renderBefore)&&void 0!==a?a:null;s._$litPart$=n=new rt(e.insertBefore(F(),t),t,void 0,null!=i?i:{})}return n._$AI(t),n})(e,this.renderRoot,this.renderOptions)}connectedCallback(){var t;super.connectedCallback(),null===(t=this._$Do)||void 0===t||t.setConnected(!0)}disconnectedCallback(){var t;super.disconnectedCallback(),null===(t=this._$Do)||void 0===t||t.setConnected(!1)}render(){return J}}mt._$litElement$=!0,mt.finalized=!0,null===(a=gt.litElementHydrateSupport)||void 0===a||a.call(gt,{LitElement:mt});const _t=gt.litElementPolyfillSupport;null==_t||_t({LitElement:mt}),(null!==(s=gt.litElementVersions)&&void 0!==s?s:gt.litElementVersions=[]).push("4.2.2");const ft=new Set(["unknown","unavailable","","none"]);function bt(t,e,i,o){const a={type:"poolwise/doses",start:i.toISOString(),end:o.toISOString()};return e&&(a.entry_id=e),t.callWS(a).then(t=>Array.isArray(t)?t.filter(t=>!t.discarded):[])}function vt(t,e){if(!t||!e)return;const i=t.states[e];return i&&!ft.has(i.state)?i:void 0}function wt(t,e){const i=vt(t,e);if(!i)return null;const o=Number(i.state);return Number.isFinite(o)?o:null}function $t(t,e){const i=vt(t,e);return i?"on"===i.state||"off"!==i.state&&null:null}async function xt(t,e,i,o){const a=e.filter(Boolean);if(!a.length)return{};return await t.callWS({type:"history/history_during_period",start_time:i.toISOString(),end_time:o.toISOString(),entity_ids:a,minimal_response:!0,no_attributes:!0,significant_changes_only:!1})||{}}function yt(t){const e=[];for(const i of t||[]){if(ft.has(i.s))continue;const t=Number(i.s);Number.isFinite(t)&&e.push({t:1e3*i.lu,v:t})}return e}function kt(t,e,i=t=>"on"===t){const o=[];let a=null;for(const e of t||[]){const t=1e3*e.lu,s=i(e.s);s&&null===a&&(a=t),s||null===a||(o.push({start:a,end:t}),a=null)}return null!==a&&o.push({start:a,end:e}),o}function St(t,e,i=240){if(t.length<=i)return t;const o=(e.end-e.start)/i,a=[];let s=0;for(let n=0;n<i;n++){const i=e.start+(n+1)*o;let r=0,l=0,d=1/0,p=-1/0;for(;s<t.length&&t[s].t<i;){const e=t[s].v;r+=e,l++,e<d&&(d=e),e>p&&(p=e),s++}l&&a.push({t:i-o/2,v:r/l,lo:d,hi:p})}return a}async function At(t,e,i,o,a,s){const n=e.filter(Boolean);if(!n.length)return{};return await t.callWS({type:"recorder/statistics_during_period",start_time:i.toISOString(),end_time:o.toISOString(),statistic_ids:n,period:a,types:s})||{}}function Mt(t){const e=[];for(const i of t||[])null!==i.change&&void 0!==i.change&&e.push({t:i.start,v:Math.max(i.change,0)});return e}function Pt(t,e){let i=null;for(const o of t){if(o.t>e)break;i=o}return i}function Ct(t,e){let i=null,o=1/0;for(const a of t){const t=Math.abs(a.t-e);t<o&&(o=t,i=a)}return i}function Et(t,e){if(!t)return e;const[i,o,a]=t.split(":").map(Number);return Number.isFinite(i)?i+(o||0)/60+(a||0)/3600:e}const zt=()=>"function"==typeof window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;let Ht="undefined"!=typeof navigator&&"number"==typeof navigator.hardwareConcurrency&&navigator.hardwareConcurrency<=4&&!function(t=navigator.userAgent||"",e=navigator.maxTouchPoints||0){return!!/iPhone|iPad|iPod/i.test(t)||/Macintosh/i.test(t)&&e>1}()||void 0,Lt=!1;const Dt=new Set;function Tt(){return Ht}const Nt={loading:"Loading PoolWise…",error:"PoolWise is not available",error_hint:"Check that the integration is set up and loaded.",water:"Water",air:"Air",stale:"old reading",no_flow:"no flow",not_validated:"not validated",valid_in:"valid in {minutes} min",ago_hours:"{hours} h ago",ago_days:"{days} d ago",render_error:"PoolWise could not draw this card",pump_on:"Pump running",pump_off:"Pump stopped",pump_unknown:"Pump unknown",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancel boost",boost_left:"{time} left",urgency:"Urgent",interlock:"Dosing without flow",ph:"pH",orp:"ORP",setpoint:"setpoint",filtration:"Filtration today",done:"Done",solar:"Solar",grid:"Grid",pending:"Pending",deadline:"Deadline",hours_of:"{done} of {target} h",hours_max:"max {max} h",manual_mode:"Manual",manual_until:"{hours} h a day until {date}",manual_until_changed:"{hours} h a day until you change it",acid:"Acid",chlorine:"Chlorine",days_left:"{days} d left",low:"low",empty:"empty",blocked:"blocked",probes:"Probes",probe_ph:"pH probe",probe_orp:"ORP probe",confidence_high:"High confidence",confidence_medium:"Medium confidence",confidence_low:"Low confidence",recalibrate_in:"recalibrate in {days} d",recalibrate_overdue:"recalibration {days} d overdue",life_left:"{percent} % life",health_good:"in good shape",health_fair:"fair",health_worn:"worn",validating:"new, being validated",tasks_title:"Tasks for you",task_done:"Done",calib_title:"Calibration",calib_next:"Next step",calib_cancel:"Cancel",calib_reading:"reads {value}",model:"Model",model_learning:"Learning",temperature:"Temperature",consumption:"Product dosed",filtration_hours:"Filtration hours per day",dose:"dose",average:"average",pump_running_band:"pump running",ideal_band:"ideal band",no_data:"No data in this range",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 year",charts_title:"Pool charts",ed_entry:"PoolWise entry",ed_title:"Title",ed_theme:"Style",ed_theme_glass:"Dark glass",ed_theme_auto:"Follow the Home Assistant theme",ed_language:"Language",ed_language_auto:"Automatic (your profile, then the server)",ed_language_es:"Spanish",ed_language_en:"English",ed_range:"Default range",ed_show_pool:"Pool",ed_show_gauges:"pH and ORP gauges",ed_show_sparklines:"24 h mini charts",ed_show_timeline:"Filtration plan",ed_show_bottles:"Bottles",ed_show_probes:"Probes",ed_show_tasks:"Tasks for you",ed_show_explanation:"What it is doing and why",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperature",ed_show_consumption:"Product dosed",ed_show_filtration:"Filtration hours",ed_sections:"Sections",ed_only_entry:"(the only pool)",uv:"UV",dose_progress:"{product} {done}/{target} mL",dose_volume:"{product} {done} mL",dose_minutes:"{minutes} min",dose_last:"Last dose: {product} {volume} · {time}",dose_no_flow:"Dosing without flow",mixing_wait:"waiting for the {time} dose to mix · ~{minutes} min left",mixing_settle:"the {time} dose has mixed, waiting for a steady reading",mixing_paused:"{time} dose: the mixing goes on when the pump starts",pill_mixing:"{product}: {time} dose mixing · ~{minutes} min",pill_settle:"{product}: {time} dose mixed, measuring",pill_paused:"{product}: mixing paused, pump stopped",dose_origin:"Origin",dose_started:"Started",dose_ended:"Ended",dose_mode:"Mode",origin_poolwise_auto:"PoolWise automatic",origin_poolwise_manual:"PoolWise manual",origin_external:"External",origin_manual_log:"Poured by hand",mode_off:"Off",mode_shadow:"Shadow",mode_auto:"Automatic",suggest_add:"Add ~{amount} of {product}",suggest_half:"half now: {amount}",suggest_none:"No {product} needed",log_dose:"Log dose",log_confirm:"Save",log_cancel:"Cancel",log_volume:"Amount poured",alarm:"Alarm",ed_dosing_animation:"Dose animations",ed_anim_off:"Off (progress and texts only)",ed_anim_simple:"Simple (bubbles)",ed_anim_full:"Full (dosers, drops and bubbles)",ed_force_animation:"Always animate at this level (no slow-device check)",log_failed:"The dose could not be logged",ed_show_weather:"Weather line",pump_start_question:"Start a {hours} h boost?",pump_start_question_plain:"Start a boost?",pump_start_note:"The pump runs for that long, then PoolWise goes back to its plan.",pump_start:"Start boost",pump_cancel_question:"Cancel the boost?",pump_cancel_note:"PoolWise takes the pump back to its plan.",pump_reason_note:"Switching it off by hand would block today's filtration, so it is not offered here.",pump_back:"Back",pump_close:"Close",pump_failed:"The order could not be sent",bottle_unconfirmed:"{amount} counted without effect",ratio:"Learned dose response",ratio_acid:"{amount} mL per 0.1 pH",ratio_chlorine:"{amount} mL per 10 mV",ratio_configured:"configured {amount}",ed_show_pump_button:"Pump button (boost, with confirmation)",ed_show_ratio:"Learned dose response",ed_background_effects:"Background effects (waves and blur)",ed_effects_auto:"Automatic (light on slow devices)",ed_effects_full:"Full",ed_effects_light:"Light (slow waves, no blur)",ed_effects_off:"Off (still water, no blur)",ed_show_care:"Pool care (swimming, SolarSplit, balance, filter)",swim_ok:"Safe to swim",swim_no:"Better not swim",solarsplit:"SolarSplit",coord_run:"keeps the pump running until {time} ({what})",coord_hold:"will not stop the pump until {time} ({what})",coord_refused:"request refused ({what}): {reason}",coord_unmanaged:"does not switch the pump now: {reason}",safety_stop:"Pump stopped for safety",safety_no_flow:"it was on and moved no water; check it and acknowledge",scale_unconfirmed:"the last dose did not leave the bottle: air in the line or an empty bottle",probe_decalibrated:"not trusted: its product is not dosed",probe_acknowledged:"not trusted (acknowledged)",balance:"Water balance",lsi:"LSI {value}",cya_high:"stabiliser {cya} ppm: keep free chlorine above {min} ppm",filter:"Filter",filter_since:"{hours} h of pump since it was cleaned",filter_deviation:"power {percent} %",tablets:"Tablets",tablets_left:"{count} in the floater, {days} d left",frost:"Frost",frost_on:"the pump runs so the water does not freeze",shock:"Shock",by_hand:"By hand",byhand_liquid:"of liquid chlorine",byhand_granular:"of chlorine",byhand_acid:"of acid",byhand_acid_then_chlorine:"of liquid chlorine, after lowering the pH",byhand_measure:"Measure with the test kit"},qt={loading:"Cargando PoolWise…",error:"PoolWise no está disponible",error_hint:"Comprueba que la integración está configurada y cargada.",water:"Agua",air:"Aire",stale:"lectura antigua",no_flow:"sin caudal",not_validated:"sin validar",valid_in:"válido en {minutes} min",ago_hours:"hace {hours} h",ago_days:"hace {days} d",render_error:"PoolWise no ha podido dibujar esta tarjeta",pump_on:"Bomba en marcha",pump_off:"Bomba parada",pump_unknown:"Bomba desconocida",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancelar Boost",boost_left:"quedan {time}",urgency:"Urgente",interlock:"Dosificación sin caudal",ph:"pH",orp:"ORP",setpoint:"consigna",filtration:"Filtrado de hoy",done:"Hecho",solar:"Solar",grid:"Red",pending:"Pendiente",deadline:"Hora límite",hours_of:"{done} de {target} h",hours_max:"máx. {max} h",manual_mode:"Manual",manual_until:"{hours} h al día hasta el {date}",manual_until_changed:"{hours} h al día hasta que lo cambies",acid:"Ácido",chlorine:"Cloro",days_left:"{days} d restantes",low:"baja",empty:"vacía",blocked:"bloqueado",probes:"Sondas",probe_ph:"Sonda de pH",probe_orp:"Sonda de ORP",confidence_high:"Confianza alta",confidence_medium:"Confianza media",confidence_low:"Confianza baja",recalibrate_in:"recalibrar en {days} d",recalibrate_overdue:"recalibración atrasada {days} d",life_left:"{percent} % de vida",health_good:"en buen estado",health_fair:"regular",health_worn:"gastada",validating:"nueva, en validación",tasks_title:"Tareas para ti",task_done:"Hecho",calib_title:"Calibración",calib_next:"Siguiente paso",calib_cancel:"Cancelar",calib_reading:"lee {value}",model:"Modelo",model_learning:"Aprendiendo",temperature:"Temperatura",consumption:"Producto dosificado",filtration_hours:"Horas de filtrado por día",dose:"dosis",average:"media",pump_running_band:"bomba en marcha",ideal_band:"banda ideal",no_data:"Sin datos en este rango",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 año",charts_title:"Gráficas de la piscina",ed_entry:"Entrada de PoolWise",ed_title:"Título",ed_theme:"Estilo",ed_theme_glass:"Cristal oscuro",ed_theme_auto:"Seguir el tema de Home Assistant",ed_language:"Idioma",ed_language_auto:"Automático (tu perfil y, si no, el servidor)",ed_language_es:"Español",ed_language_en:"Inglés",ed_range:"Rango por defecto",ed_show_pool:"Piscina",ed_show_gauges:"Indicadores de pH y ORP",ed_show_sparklines:"Minigráficas de 24 h",ed_show_timeline:"Plan de filtrado",ed_show_bottles:"Garrafas",ed_show_probes:"Sondas",ed_show_tasks:"Tareas para ti",ed_show_explanation:"Qué está haciendo y por qué",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperatura",ed_show_consumption:"Producto dosificado",ed_show_filtration:"Horas de filtrado",ed_sections:"Secciones",ed_only_entry:"(la única piscina)",uv:"UV",dose_progress:"{product} {done}/{target} mL",dose_volume:"{product} {done} mL",dose_minutes:"{minutes} min",dose_last:"Última dosis: {product} {volume} · {time}",dose_no_flow:"Dosificando sin caudal",mixing_wait:"esperando la mezcla de la dosis de las {time} · faltan ~{minutes} min",mixing_settle:"la dosis de las {time} ya se ha mezclado, esperando una lectura estable",mixing_paused:"dosis de las {time}: la mezcla sigue cuando arranque la depuradora",pill_mixing:"{product}: mezcla de la dosis de las {time} · ~{minutes} min",pill_settle:"{product}: dosis de las {time} mezclada, midiendo",pill_paused:"{product}: mezcla en pausa, bomba parada",dose_origin:"Origen",dose_started:"Inicio",dose_ended:"Fin",dose_mode:"Modo",origin_poolwise_auto:"PoolWise automático",origin_poolwise_manual:"PoolWise manual",origin_external:"Externa",origin_manual_log:"Echada a mano",mode_off:"Apagado",mode_shadow:"Sombra",mode_auto:"Automático",suggest_add:"Echa ~{amount} de {product}",suggest_half:"la mitad ahora: {amount}",suggest_none:"No hace falta {product}",log_dose:"Apuntar dosis",log_confirm:"Guardar",log_cancel:"Cancelar",log_volume:"Cantidad echada",alarm:"Alarma",ed_dosing_animation:"Animaciones de dosis",ed_anim_off:"Desactivadas (solo progreso y textos)",ed_anim_simple:"Simple (burbujas)",ed_anim_full:"Completa (dosificadores, gotas y burbujas)",ed_force_animation:"Animar siempre a este nivel (sin detección de dispositivo lento)",log_failed:"No se ha podido apuntar la dosis",ed_show_weather:"Línea del tiempo meteorológico",pump_start_question:"¿Iniciar un Boost de {hours} h?",pump_start_question_plain:"¿Iniciar un Boost?",pump_start_note:"La bomba funciona ese tiempo y después PoolWise vuelve a su plan.",pump_start:"Iniciar Boost",pump_cancel_question:"¿Cancelar el Boost?",pump_cancel_note:"PoolWise devuelve la bomba a su plan.",pump_reason_note:"Apagarla a mano bloquearía el filtrado de hoy, por eso no se ofrece aquí.",pump_back:"Volver",pump_close:"Cerrar",pump_failed:"No se ha podido enviar la orden",bottle_unconfirmed:"{amount} contados sin efecto",ratio:"Respuesta aprendida a la dosis",ratio_acid:"{amount} mL por 0,1 pH",ratio_chlorine:"{amount} mL por 10 mV",ratio_configured:"configurado {amount}",ed_show_pump_button:"Botón de la bomba (Boost, con confirmación)",ed_show_ratio:"Respuesta aprendida a la dosis",ed_background_effects:"Efectos de fondo (olas y desenfoque)",ed_effects_auto:"Automático (ligero en dispositivos lentos)",ed_effects_full:"Completo",ed_effects_light:"Ligero (olas lentas, sin desenfoque)",ed_effects_off:"Desactivado (agua quieta, sin desenfoque)",ed_show_care:"Cuidado de la piscina (baño, SolarSplit, equilibrio, filtro)",swim_ok:"Apta para el baño",swim_no:"Mejor no bañarse",solarsplit:"SolarSplit",coord_run:"mantiene la bomba en marcha hasta las {time} ({what})",coord_hold:"no parará la bomba hasta las {time} ({what})",coord_refused:"petición rechazada ({what}): {reason}",coord_unmanaged:"no maneja la bomba ahora: {reason}",safety_stop:"Bomba parada por seguridad",safety_no_flow:"estaba encendida y no movía agua; revísala y confirma",scale_unconfirmed:"la última dosis no salió de la garrafa: aire en el conducto o garrafa vacía",probe_decalibrated:"no fiable: su producto no se dosifica",probe_acknowledged:"no fiable (confirmado)",balance:"Equilibrio del agua",lsi:"LSI {value}",cya_high:"estabilizante {cya} ppm: mantén el cloro libre por encima de {min} ppm",filter:"Filtro",filter_since:"{hours} h de bomba desde la limpieza",filter_deviation:"potencia {percent} %",tablets:"Pastillas",tablets_left:"{count} en el dosificador, quedan {days} d",frost:"Heladas",frost_on:"la bomba funciona para que el agua no se hiele",shock:"Choque",by_hand:"A mano",byhand_liquid:"de cloro líquido",byhand_granular:"de cloro",byhand_acid:"de ácido",byhand_acid_then_chlorine:"de cloro líquido, después de bajar el pH",byhand_measure:"Mide con el kit"},Ft={en:{boost:"Boost",running:"Filtering",pending:"Hours pending",guaranteed_done:"Guaranteed hours done",done:"Done for today"},es:{boost:"Boost",running:"Filtrando",pending:"Horas pendientes",guaranteed_done:"Horas garantizadas hechas",done:"Hecho por hoy"}},Ot={en:{off:"Off",management_off:"Automatic management off",not_configured:"Dose actions not set",pump_off:"Waiting for the pump",waiting_flow:"Waiting for flow",no_reading:"No reading",stale_reading:"Reading too old",out_of_range:"Reading not credible",verifying:"Probe being checked",dosing:"Dosing",mixing:"Mixing",blocked:"Blocked",in_range:"Fine",cannot_correct:"Cannot correct",ph_first:"pH goes first",ph_too_high:"pH too high",low_confidence:"Probe not trusted",bottle_empty:"Bottle empty",waiting_other:"Pause between products",daily_limit:"Daily limit reached",would_dose:"Would dose (shadow)",dose_requested:"Dose requested",retry_wait:"Waiting to retry",waiting_hold:"Waiting for SolarSplit",hold_rejected:"Pump not guaranteed",stop_soon:"The pump stops soon",waiting_evening:"Waiting for dusk",scale_unconfirmed:"Dose not confirmed by the scale",safety_stop:"Pump stopped for safety",awaiting_check:"Waiting for a check of the probe"},es:{off:"Apagado",management_off:"Gestión automática apagada",not_configured:"Acciones de dosis sin configurar",pump_off:"Esperando a la bomba",waiting_flow:"Esperando caudal",no_reading:"Sin lectura",stale_reading:"Lectura antigua",out_of_range:"Lectura no creíble",verifying:"Verificando la sonda",dosing:"Dosificando",mixing:"Mezclando",blocked:"Bloqueado",in_range:"Correcto",cannot_correct:"No puede corregir",ph_first:"Primero el pH",ph_too_high:"pH demasiado alto",low_confidence:"Sonda no fiable",bottle_empty:"Garrafa vacía",waiting_other:"Pausa entre productos",daily_limit:"Tope diario alcanzado",would_dose:"Dosificaría (sombra)",dose_requested:"Dosis pedida",retry_wait:"Esperando para reintentar",waiting_hold:"Esperando a SolarSplit",hold_rejected:"Bomba no garantizada",stop_soon:"La bomba se para pronto",waiting_evening:"Esperando al atardecer",scale_unconfirmed:"Dosis sin confirmar por la báscula",safety_stop:"Bomba parada por seguridad",awaiting_check:"Esperando una comprobación de la sonda"}},Rt={coordination:{en:{independent:"Independent",proposed:"Cooperative mode available",cooperative:"Cooperative",degraded:"Connection lost"},es:{independent:"Independiente",proposed:"Modo cooperativo disponible",cooperative:"Cooperativo",degraded:"Conexión perdida"}},request:{en:{boost:"boost",dose:"a dose",dose_acid:"the acid dose",dose_chlorine:"the chlorine dose",reading:"a fresh reading",shock:"shock chlorination",frost:"frost protection"},es:{boost:"boost",dose:"una dosis",dose_acid:"la dosis de ácido",dose_chlorine:"la dosis de cloro",reading:"una lectura fresca",shock:"cloración de choque",frost:"protección antiheladas"}},swim:{en:{ph_out_of_range:"pH out of range",orp_out_of_range:"ORP out of range",no_reading:"no recent reading",recent_dose:"a product was just dosed",not_mixed:"the last dose has not mixed yet",shock:"shock chlorination under way",free_chlorine_high:"free chlorine too high",safety_stop:"the pump is stopped for safety"},es:{ph_out_of_range:"pH fuera de rango",orp_out_of_range:"ORP fuera de rango",no_reading:"sin lectura reciente",recent_dose:"se acaba de dosificar producto",not_mixed:"la última dosis aún no se ha mezclado",shock:"cloración de choque en curso",free_chlorine_high:"cloro libre demasiado alto",safety_stop:"la bomba está parada por seguridad"}},balance:{en:{balanced:"balanced",slightly_corrosive:"slightly corrosive",slightly_scaling:"slightly scaling",corrosive:"corrosive",scaling:"scaling",unknown:"not enough data"},es:{balanced:"equilibrada",slightly_corrosive:"algo corrosiva",slightly_scaling:"algo incrustante",corrosive:"corrosiva",scaling:"incrustante",unknown:"faltan datos"}},filter:{en:{ok:"clean",getting_dirty:"getting dirty",clogged:"needs cleaning",no_flow:"no flow",learning:"learning the clean power"},es:{ok:"limpio",getting_dirty:"ensuciándose",clogged:"hay que limpiarlo",no_flow:"sin caudal",learning:"aprendiendo la potencia en limpio"}},shock:{en:{pending:"waiting for the night and the pH",dosing:"dosing",active:"under way"},es:{pending:"esperando a la noche y al pH",dosing:"dosificando",active:"en curso"}},refusal:{en:{water_heater_priority:"hot water comes first right now",safety_stop:"the pump is stopped for safety",grid_limit:"the grid limit would be exceeded",shadow:"the load is in shadow mode in SolarSplit",unmanaged:"SolarSplit does not manage the load",paused:"SolarSplit is paused",blocked:"the load is blocked in SolarSplit",manual:"the pump was switched by hand",unavailable:"the pump switch is unavailable",expired:"the request arrived too late",invalid:"SolarSplit did not understand the request",not_supported:"SolarSplit does not support this request",too_short:"the pump was only guaranteed for less than the dose takes",dose_too_long:"the dose takes longer than the longest hold allowed",no_answer:"SolarSplit did not answer",not_sent:"the request could not be sent",stop_notice:"the pump is about to stop",rejected:"SolarSplit refused it"},es:{water_heater_priority:"el agua caliente va primero ahora mismo",safety_stop:"la bomba está parada por seguridad",grid_limit:"se superaría el límite de red",shadow:"la carga está en modo sombra en SolarSplit",unmanaged:"SolarSplit no gestiona la carga",paused:"SolarSplit está en pausa",blocked:"la carga está bloqueada en SolarSplit",manual:"la bomba se ha accionado a mano",unavailable:"el interruptor de la bomba no está disponible",expired:"la petición llegó demasiado tarde",invalid:"SolarSplit no ha entendido la petición",not_supported:"SolarSplit no admite esta petición",too_short:"solo se garantizaba la bomba menos de lo que dura la dosis",dose_too_long:"la dosis dura más que la retención máxima permitida",no_answer:"SolarSplit no ha contestado",not_sent:"no se ha podido enviar la petición",stop_notice:"la bomba está a punto de pararse",rejected:"SolarSplit la ha rechazado"}}};function Bt(t,e,i){var o,a,s;const n=Ut(t)?"es":"en",r=String(null!=i?i:"");return null!==(s=null===(a=null===(o=Rt[e])||void 0===o?void 0:o[n])||void 0===a?void 0:a[r])&&void 0!==s?s:r.replace(/_/g," ")}function jt(t){const e=(t||"").toLowerCase();return e.startsWith("es")||e.startsWith("en")}function Ut(t){return t.toLowerCase().startsWith("es")}function Wt(t){var e;return(null===(e=null==t?void 0:t.locale)||void 0===e?void 0:e.language)||(null==t?void 0:t.language)||void 0}function It(t,e){var i;if("es"===e||"en"===e)return e;const o=Wt(t);if(jt(o))return o;const a=null===(i=null==t?void 0:t.config)||void 0===i?void 0:i.language;return jt(a)?a:"en"}function Vt(t,e,i={}){var o,a;let s=null!==(a=null!==(o=(Ut(t)?qt:Nt)[e])&&void 0!==o?o:Nt[e])&&void 0!==a?a:e;for(const[t,e]of Object.entries(i))s=s.replace(`{${t}}`,String(e));return s}function Gt(t,e,i=1){if(null==e||!Number.isFinite(e))return"—";const o=e.toFixed(i);return Ut(t)?o.replace(".",","):o}const Xt="undefined"!=typeof CSS&&"function"==typeof CSS.supports&&CSS.supports("container-type","inline-size");let Yt;class Zt extends mt{constructor(){super(...arguments),this._failed=!1,this._slow=!0===Tt(),this._loading=!1,this._retryAt=0}get _lang(){var t;return It(this.hass,null===(t=this._config)||void 0===t?void 0:t.language)}connectedCallback(){var t;super.connectedCallback(),!0===Tt()&&(this._slow=!0),this._stopListening=(t=()=>{this._slow=!0},Dt.add(t),()=>{Dt.delete(t)}),function(){if(void 0===Yt){if(!document.body)return!0;const t=document.createElement("div");t.style.cssText="display:flex;flex-direction:column;row-gap:1px;position:absolute;visibility:hidden",t.appendChild(document.createElement("div")),t.appendChild(document.createElement("div")),document.body.appendChild(t),Yt=1===t.scrollHeight,document.body.removeChild(t)}return Yt}()||this.classList.add("pw-no-gap"),Xt||!("ResizeObserver"in window)||this._sizer||(this._sizer=new ResizeObserver(t=>{const e=t[0].contentRect.width;e&&(this.classList.toggle("pw-wide",e>=this.breakpoints.wide),this.classList.toggle("pw-narrow",e<=this.breakpoints.narrow))}),this._sizer.observe(this))}disconnectedCallback(){var t;super.disconnectedCallback(),null===(t=this._stopListening)||void 0===t||t.call(this),this._stopListening=void 0,this._sizer&&(this._sizer.disconnect(),this._sizer=void 0)}render(){try{const t=this.renderCard();return this._lastError=void 0,t}catch(t){const e=t instanceof Error?t.message:String(t);return e!==this._lastError&&(this._lastError=e,console.error("PoolWise: the card could not be drawn",t)),Z`<ha-card>
        <div class="message">
          <b>${Vt(this._lang,"render_error")}</b>
          <code>${e}</code>
        </div>
      </ha-card>`}}languageChanged(t){var e;const i=null===(e=this._config)||void 0===e?void 0:e.language;return It(t,i)!==It(this.hass,i)||Wt(t)!==Wt(this.hass)}extraEntities(){return[]}poolReady(){}willUpdate(t){var e;if(t.has("_config")){const t="auto"===(null===(e=this._config)||void 0===e?void 0:e.theme)?"auto":"glass";this.getAttribute("theme")!==t&&this.setAttribute("theme",t)}const i=this.effects();this.getAttribute("effects")!==i&&this.setAttribute("effects",i),this._maybeLoad()}effects(){var t;const e=null===(t=this._config)||void 0===t?void 0:t.background_effects;return"full"===e||"light"===e||"off"===e?e:zt()?"off":this._slow||!0===Tt()||function(t=navigator.userAgent||""){if(!/Android/i.test(t))return!1;const e=/Chrome\/(\d+)/.exec(t);return!!e&&((/;\s*wv\)/.test(t)||/Version\/\d+\.\d+ Chrome\//.test(t))&&Number(e[1])<100)}()?"light":"full"}syncDark(){var t,e;const i=!0===(null===(e=null===(t=this.hass)||void 0===t?void 0:t.themes)||void 0===e?void 0:e.darkMode);this.hasAttribute("dark")!==i&&this.toggleAttribute("dark",i)}shouldUpdate(t){if(this.syncDark(),t.size>1||!t.has("hass"))return!0;const e=t.get("hass");if(!e||!this.hass||!this._pool)return!0;if(this.languageChanged(e))return!0;const i=[...Object.values(this._pool.entities),...Object.values(this._pool.sources),...this.extraEntities()];for(const t of i)if(t&&e.states[t]!==this.hass.states[t])return!0;return!1}_maybeLoad(){if(!this.hass||!this._config||this._loading)return;const t=this._config.entry_id||null;this._pool&&this._loadedEntry===t||this._failed&&this._loadedEntry===t&&Date.now()<this._retryAt||(this._loading=!0,this._loadedEntry=t,function(t,e){const i={type:"poolwise/config"};return e&&(i.entry_id=e),t.callWS(i)}(this.hass,t||void 0).then(t=>{this._pool=t,this._failed=!1,this.poolReady()}).catch(()=>{this._pool=void 0,this._failed=!0,this._retryAt=Date.now()+3e4,window.setTimeout(()=>this.requestUpdate(),30100)}).finally(()=>{this._loading=!1}))}eid(t){var e;return null===(e=this._pool)||void 0===e?void 0:e.entities[t]}entity(t){return vt(this.hass,this.eid(t))}value(t){return wt(this.hass,this.eid(t))}on(t){return $t(this.hass,this.eid(t))}stateText(t){var e,i,o,a;const s=this.entity(t);if(!s)return null;const n=function(t,e,i){const o=Ut(t)?"es":"en";return"filtration_status"===e?Ft[o][i]:"acid_status"===e||"chlorine_status"===e?Ot[o][i]:void 0}(this._lang,t,s.state);if(n&&!function(t,e){return!(!t||!e)&&t.toLowerCase().split("-")[0]===e.toLowerCase().split("-")[0]}(this._lang,Wt(this.hass)))return n;try{return null!==(a=null!==(o=null===(i=null===(e=this.hass)||void 0===e?void 0:e.formatEntityState)||void 0===i?void 0:i.call(e,s))&&void 0!==o?o:n)&&void 0!==a?a:s.state}catch{return null!=n?n:s.state}}}function Kt(t,e,i){const o=i.map(([t,e])=>`${t}{${e}}`).join(""),a=i.map(([t,i])=>`${(t=>t.split(",").map(t=>`:host(.${e}) ${t.trim()}`).join(","))(t)}{${i}}`).join("");return c(`@container ${t}{${o}}${a}`)}function Jt(t){return c(t.map(([t,e,i])=>`:host(.pw-no-gap) ${t}{margin-${e}:${i}px}`).join(""))}Zt.properties={hass:{attribute:!1},_config:{state:!0},_pool:{state:!0},_failed:{state:!0},_slow:{state:!0}};const Qt=c("--pw-bg:linear-gradient(150deg,rgba(16,34,54,0.95) 0%,rgba(8,20,36,0.93) 55%,rgba(6,26,40,0.94) 100%)"),te=h`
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
      ${Qt};
    }
  }
  /* Background effects light and off: no blur anywhere. */
  :host([effects="light"]),
  :host([effects="off"]) {
    --pw-blur: none;
  }
  :host([effects="light"]:not([theme="auto"])),
  :host([effects="off"]:not([theme="auto"])) {
    ${Qt};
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
  ${Jt([[".header > * + *","left",8],[".chip > .dot","right",6],[".chip > svg","right",6]])}
`,ee=36e5,ie=864e5,oe=3e5,ae=["24h","7d","30d","1y"],se={"24h":{length:ie,lines:null,history:!0,doses:"hour",bars:"hour",barMs:ee,filtration:"day",filtrationLength:7*ie},"7d":{length:7*ie,lines:"5minute",history:!0,doses:"hour",bars:"day",barMs:ie,filtration:"day",filtrationLength:7*ie},"30d":{length:30*ie,lines:"hour",history:!1,doses:"hour",bars:"day",barMs:ie,filtration:"day",filtrationLength:30*ie},"1y":{length:365*ie,lines:"day",history:!1,doses:"day",bars:"week",barMs:7*ie,filtration:"week",filtrationLength:365*ie}};function ne(t,e,i=4){var o;const a=(e-t||1)/i,s=10**Math.floor(Math.log10(a)),n=null!==(o=[1,2,2.5,5,10].map(t=>t*s).find(t=>t>=a))&&void 0!==o?o:a,r=[];for(let i=Math.ceil(t/n)*n;i<=e+1e-6*n;i+=n)r.push(Number(i.toFixed(6)));return r}function re(t){const e=t.length>1?Math.abs(t[1]-t[0]):1;return e>=1?0:e>=.1?1:2}class le extends Zt{constructor(){super(...arguments),this._range="24h",this._hover=null,this._width=0,this._busy=!1,this._loadedAt=0,this._request=0,this.breakpoints={wide:560,narrow:559}}static getConfigElement(){return document.createElement("poolwise-chart-card-editor")}static getStubConfig(){return{theme:"glass",range:"24h"}}setConfig(t){var e;if(!t)throw new Error("Invalid configuration");const i=null===(e=this._config)||void 0===e?void 0:e.range;this._config&&!1!==this._config.show_ratio!=(!1!==t.show_ratio)&&(this._loadedAt=0),this._config={...t},t.range&&t.range!==i&&ae.includes(t.range)&&(this._range=t.range,this._loadedAt=0)}getCardSize(){return 12}getGridOptions(){return{columns:12,min_columns:6,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>this._load(),6e4),this._resize=new ResizeObserver(t=>{const e=Math.floor(t[0].contentRect.width);e&&Math.abs(e-this._width)>4&&(this._width=e)}),this._resize.observe(this)}disconnectedCallback(){var t;super.disconnectedCallback(),window.clearInterval(this._timer),null===(t=this._resize)||void 0===t||t.disconnect()}poolReady(){this._loadedAt=0,this._load()}extraEntities(){return[]}shouldUpdate(t){return this.syncDark(),1!==t.size||!t.has("hass")||!this._pool||this.languageChanged(t.get("hass"))}_show(t){var e;return!1!==(null===(e=this._config)||void 0===e?void 0:e[t])}_setRange(t){t!==this._range&&(this._range=t,this._hover=null,this._loadedAt=0,this._load())}async _load(){const t=this.hass,e=this._pool;if(!t||!e)return;const i=Date.now();if(i-this._loadedAt<oe)return;this._loadedAt=i;const o=++this._request,a=this._range,s=se[a],n={start:i-s.length,end:i},r=new Date(n.start),l=new Date(i),d=e.entities,p=e.sources.air_temperature||"",c=[d.ph,d.orp,d.water_temperature,p,...this._show("show_ratio")?[d.acid_response,d.chlorine_response]:[]].filter(Boolean);this._busy=!0;try{const h=s.history?[d.pump_running,d.acid_dosed_today,d.chlorine_dosed_today,...s.lines?[]:c]:[],u=new Date(i);u.setHours(24,0,0,0);const g="hour"===s.bars?Math.ceil(i/ee)*ee:u.getTime(),m={start:g-s.length,end:g},_={start:u.getTime()-s.filtrationLength,end:u.getTime()},[f,b,v,w,$,x]=await Promise.all([h.length?xt(t,h,r,l):Promise.resolve({}),s.lines?At(t,c,r,l,s.lines,["mean","min","max"]):Promise.resolve({}),s.history?Promise.resolve({}):At(t,[d.acid_consumed,d.chlorine_consumed],r,l,s.doses,["change"]),At(t,[d.acid_consumed,d.chlorine_consumed],new Date(m.start),l,s.bars,["change"]),At(t,[d.filtered_hours_today],new Date(_.start),l,s.filtration,["change","max"]),bt(t,e.entry_id,r,l).catch(()=>null)]);if(o!==this._request)return;const y=f,k=t=>t?s.lines?function(t){var e,i;const o=[];for(const a of t||[])null!==a.mean&&void 0!==a.mean&&o.push({t:(a.start+a.end)/2,v:a.mean,lo:null!==(e=a.min)&&void 0!==e?e:void 0,hi:null!==(i=a.max)&&void 0!==i?i:void 0});return o}(b[t]):St(yt(y[t]),n,288):[],S=(t,e,i)=>{if(x)return function(t,e,i){const o=[];for(const a of t){const t=Date.parse(null==a?void 0:a.started_at),s=Number(null==a?void 0:a.volume_ml);(null==a?void 0:a.product)===e&&Number.isFinite(t)&&Number.isFinite(s)&&(t<i.start||t>i.end||s<=0||o.push({t,v:s,logged:!0,origin:a.origin,response:a.response,target:a.target_ml}))}return o.sort((t,e)=>t.t-e.t)}(x,t,n);const o=s.history?function(t,e=1){const i=[];for(let o=1;o<t.length;o++){const a=t[o].v-t[o-1].v;if(a>=e){const e=i[i.length-1];e&&t[o].t-e.t<6e5?e.v+=a:i.push({t:t[o].t,v:a})}}return i}(yt(y[e])):Mt(v[i]).filter(t=>t.v>=1);return o.map(t=>({...t,logged:!1}))},A="week"===s.filtration?7:1;this._data={range:a,span:n,ph:k(d.ph),orp:k(d.orp),water:k(d.water_temperature),air:k(p),pump:s.history?kt(y[d.pump_running],i):[],acidDoses:S("acid",d.acid_dosed_today,d.acid_consumed),chlorineDoses:S("chlorine",d.chlorine_dosed_today,d.chlorine_consumed),acidUse:Mt(w[d.acid_consumed]),chlorineUse:Mt(w[d.chlorine_consumed]),filtration:($[d.filtered_hours_today]||[]).map(t=>{var e,i;const o=1===A?null!==(e=t.max)&&void 0!==e?e:t.change:null!==(i=t.change)&&void 0!==i?i:7*t.max;return{t:t.start,v:Math.max(Number(o)||0,0)/A}}),acidRatio:this._show("show_ratio")?k(d.acid_response):[],chlorineRatio:this._show("show_ratio")?k(d.chlorine_response):[],filtrationSpan:_,barSpan:m}}catch{o===this._request&&(this._loadedAt=i-oe+3e4)}finally{o===this._request&&(this._busy=!1)}}renderCard(){if(!this._config||!this.hass)return Z``;const t=this._lang;if(!this._pool)return Z`<ha-card>
        <div class="message">
          ${this._failed?Z`<b>${Vt(t,"error")}</b>${Vt(t,"error_hint")}`:Vt(t,"loading")}
        </div>
      </ha-card>`;const e=this._data&&this._data.range===this._range?this._data:void 0,i=this._pool.settings;return Z`<ha-card>
      <div class="header">
        <div class="title">${this._config.title||Vt(t,"charts_title")}</div>
        <div class="ranges ${this._busy?"busy":""}" role="tablist">
          ${ae.map(e=>Z`<button
                role="tab"
                class=${e===this._range?"selected":""}
                aria-selected=${e===this._range}
                @click=${()=>this._setRange(e)}
              >
                ${Vt(t,`range_${e}`)}
              </button>`)}
        </div>
      </div>
      ${e&&this._width?Z`
            ${this._show("show_ph")?this._linePanel(e,Vt(t,"ph"),[{points:e.ph,colour:"var(--pw-acid-text)",label:Vt(t,"ph"),decimals:2,unit:""}],i.ph,e.acidDoses,"acid"):Q}
            ${this._show("show_orp")?this._linePanel(e,Vt(t,"orp"),[{points:e.orp,colour:"var(--pw-chlorine-text)",label:Vt(t,"orp"),decimals:0,unit:" mV"}],i.orp,e.chlorineDoses,"chlorine"):Q}
            ${this._show("show_temperature")?this._linePanel(e,Vt(t,"temperature"),[{points:e.water,colour:"var(--pw-accent)",label:Vt(t,"water"),decimals:1,unit:" °C"},{points:e.air,colour:"var(--pw-air)",label:Vt(t,"air"),decimals:1,unit:" °C"}]):Q}
            ${this._show("show_ratio")?this._ratioPanel(e):Q}
            <div class="bars-row">
              ${this._show("show_consumption")?this._consumptionPanel(e):Q}
              ${this._show("show_filtration")?this._filtrationPanel(e):Q}
            </div>
          `:Z`<div class="message">${Vt(t,"loading")}</div>`}
    </ha-card>`}_timeTicks(t,e,i){const o=this._lang,a=[],s=new Date(t.start),n=Math.max(Math.floor(i/64),2);if("24h"===e){const e=n>=8?3:n>=4?6:12;s.setMinutes(0,0,0),s.setHours(Math.ceil((s.getHours()+.01)/e)*e);for(let i=s.getTime();i<=t.end;i+=e*ee)a.push({t:i,label:`${String(new Date(i).getHours()).padStart(2,"0")}:00`})}else if("7d"===e||"30d"===e){const i="7d"===e?7:30,r=Math.max(Math.ceil(i/n),1);s.setHours(0,0,0,0),s.getTime()<t.start&&s.setDate(s.getDate()+1);for(let i=0;s.getTime()<t.end;i++)i%r===0&&a.push({t:s.getTime(),label:"7d"===e?s.toLocaleDateString(o,{weekday:"short",day:"numeric"}):s.toLocaleDateString(o,{day:"numeric",month:"short"})}),s.setDate(s.getDate()+1)}else{const e=n>=12?1:n>=6?2:3;s.setDate(1),s.setHours(0,0,0,0),s.setMonth(s.getMonth()+1);for(let i=0;s.getTime()<=t.end;i++)i%e===0&&a.push({t:s.getTime(),label:s.toLocaleDateString(o,{month:"short"})}),s.setMonth(s.getMonth()+1)}return a}_formatTime(t,e){const i=this._lang,o=new Date(t);return"1y"===e?o.toLocaleDateString(i,{day:"numeric",month:"short",year:"numeric"}):o.toLocaleString(i,{weekday:"24h"===e?void 0:"short",day:"24h"===e?void 0:"numeric",month:"30d"===e?"short":void 0,hour:"2-digit",minute:"2-digit"})}_pointer(t,e,i){const o=t.currentTarget.getBoundingClientRect(),a=t.clientX-o.left,s=e.width-e.left-e.right,n=Math.min(Math.max((a-e.left)/s,0),1);this._hover=i.start+n*(i.end-i.start)}_linePanel(t,e,i,o,a=[],s){const n=this._lang,r=t.span,l={width:Math.max(this._width-34,200),height:150,left:38,right:8,top:8,bottom:20},{width:d,height:p,left:c,right:h,top:u,bottom:g}=l,m=d-c-h,_=p-u-g,f=i.flatMap(t=>t.points),b=f.length<2;let v=b?0:Math.min(...f.map(t=>{var e;return null!==(e=t.lo)&&void 0!==e?e:t.v})),w=b?1:Math.max(...f.map(t=>{var e;return null!==(e=t.hi)&&void 0!==e?e:t.v}));if(o){const t=.5*(o.band_high-o.band_low);v=Math.min(v,o.band_low-t),w=Math.max(w,o.band_high+t)}const $=.08*(w-v)||.5;v-=$,w+=$;const x=t=>c+(t-r.start)/(r.end-r.start)*m,y=t=>u+_-(t-v)/(w-v)*_,k=ne(v,w,4),S=re(k),A=this._timeTicks(r,t.range,m),M=Math.max(...a.map(t=>t.v),1),P=a.length>40,C=a.length>240?[]:a,E=this._hover,z=null===E?[]:i.map(t=>({series:t,point:Ct(t.points,E)})).filter(t=>null!==t.point),H=null===E?null:Ct(a,E),L=H&&null!==E&&Math.abs(H.t-E)<(r.end-r.start)/60?H:null;return Z`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${e}</span>
        <span class="chart-legend">
          ${i.length>1?i.map(t=>Z`<span><i class="key" style="background:${t.colour}"></i>${t.label}</span>`):Q}
          ${o?Z`<span><i class="key band-key"></i>${Vt(n,"ideal_band")}</span>`:Q}
          ${s&&C.length?Z`<span><i class="key dose-key ${s} ${C[0].logged?"drop":""}"></i>${Vt(n,"dose")} ${Vt(n,s).toLowerCase()}</span>`:Q}
          ${t.pump.length?Z`<span><i class="key pump-key"></i>${Vt(n,"pump_running_band")}</span>`:Q}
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
          ${t.pump.map(t=>K`<rect class="pump-stripe" x=${x(Math.max(t.start,r.start))} y=${u} width=${Math.max(x(t.end)-x(Math.max(t.start,r.start)),.5)} height=${_} />`)}
          ${o?K`<rect class="ideal" x=${c} y=${y(o.band_high)} width=${m} height=${Math.max(y(o.band_low)-y(o.band_high),0)} rx="3" />
                <line class="target" x1=${c} x2=${c+m} y1=${y(o.setpoint)} y2=${y(o.setpoint)} />`:Q}
          ${k.map(t=>K`<line class="grid-line" x1=${c} x2=${c+m} y1=${y(t)} y2=${y(t)} />
                <text class="axis" x=${c-6} y=${y(t)+3.5} text-anchor="end">${Gt(n,t,S)}</text>`)}
          ${A.map(t=>K`<line class="grid-line x" x1=${x(t.t)} x2=${x(t.t)} y1=${u} y2=${u+_} />
                <text class="axis" x=${x(t.t)} y=${p-5} text-anchor="middle">${t.label}</text>`)}
          ${C.map(t=>{if(t.logged)return Q;const e=(P?3:4)+(P?3:6)*Math.sqrt(t.v/M),i=x(t.t),o=u+_;return K`<path class="dose-mark ${null!=s?s:""}" d="M${i-e/2} ${o} L${i} ${o-e} L${i+e/2} ${o} Z" />
              ${P?Q:K`<line class="dose-line ${null!=s?s:""}" x1=${i} x2=${i} y1=${u} y2=${o-e} />`}`})}
          ${i.map(e=>{const i=(e=>{const i=e.filter(t=>void 0!==t.lo&&void 0!==t.hi);if(i.length<2||"24h"===t.range)return"";const o=i.map((t,e)=>`${e?"L":"M"}${x(t.t).toFixed(1)} ${y(t.hi).toFixed(1)}`),a=i.slice().reverse().map(t=>`L${x(t.t).toFixed(1)} ${y(t.lo).toFixed(1)}`);return`${o.join(" ")} ${a.join(" ")} Z`})(e.points);return K`${i?K`<path class="envelope" d=${i} fill=${e.colour} />`:Q}
              <path class="line" d=${(t=>{let e="",i=0;const o=Math.max((r.end-r.start)/40,72e5);for(const a of t)e+=`${e&&a.t-i<o?"L":"M"}${x(a.t).toFixed(1)} ${y(a.v).toFixed(1)} `,i=a.t;return e})(e.points)} stroke=${e.colour} />`})}
          ${C.map(t=>{var e,o,a,n,r;if(!t.logged)return Q;const l=null!==(a=Pt(null!==(o=null===(e=i[0])||void 0===e?void 0:e.points)&&void 0!==o?o:[],t.t))&&void 0!==a?a:Ct(null!==(r=null===(n=i[0])||void 0===n?void 0:n.points)&&void 0!==r?r:[],t.t);if(!l)return Q;const d=(P?3:4)+(P?2:4)*Math.sqrt(t.v/M),p=x(t.t),c=Math.min(Math.max(y(l.v),u+2*d),u+_);return K`<path class="dose-drop ${null!=s?s:""} ${"external"===t.origin||"manual_log"===t.origin?"outside":""}"
              d="M${p.toFixed(1)} ${(c-2.2*d).toFixed(1)} C${(p+d).toFixed(1)} ${(c-d).toFixed(1)} ${(p+d).toFixed(1)} ${(c-.2*d).toFixed(1)} ${p.toFixed(1)} ${(c-.2*d).toFixed(1)} C${(p-d).toFixed(1)} ${(c-.2*d).toFixed(1)} ${(p-d).toFixed(1)} ${(c-d).toFixed(1)} ${p.toFixed(1)} ${(c-2.2*d).toFixed(1)} Z" />`})}
          ${b?K`<text class="axis" x=${c+m/2} y=${u+_/2} text-anchor="middle">${Vt(n,"no_data")}</text>`:Q}
          ${null!==E?K`<line class="cross" x1=${x(E)} x2=${x(E)} y1=${u} y2=${u+_} />
                ${z.map(t=>K`<circle class="cross-dot" cx=${x(t.point.t)} cy=${y(t.point.v)} r="4" stroke=${t.series.colour} />`)}`:Q}
        </svg>
        ${null!==E&&z.length?Z`<div class="tip ${x(E)>d/2?"left":""}" style="left:${x(E)}px">
              <b>${this._formatTime(E,t.range)}</b>
              ${z.map(t=>Z`<span><i class="key" style="background:${t.series.colour}"></i>${t.series.label}
                    ${Gt(n,t.point.v,t.series.decimals)}${t.series.unit}</span>`)}
              ${L&&s?this._doseTip(L,s):Q}
            </div>`:Q}
      </div>
    </div>`}_ratioLegend(t){var e,i;const o=this._lang,a=null!==(i=null===(e=this.entity(`${t}_response`))||void 0===e?void 0:e.attributes)&&void 0!==i?i:{},s="acid"===t?"ml_per_tenth":"ml_per_10mv",n=t=>"number"==typeof t&&Number.isFinite(t)?Gt(o,t,t<10?1:0):null,r=n(a[s]),l=n(a[`configured_${s}`]),d=a.confidence,p=[null!==r?`${Vt(o,t)} ${Vt(o,"acid"===t?"ratio_acid":"ratio_chlorine",{amount:r})}`:Vt(o,t)];return null!==l&&p.push(Vt(o,"ratio_configured",{amount:l})),"low"!==d&&"medium"!==d&&"high"!==d||p.push(Vt(o,`confidence_${d}`).toLowerCase()),p.join(" · ")}_ratioPanel(t){const e=this._lang,i=t.span,o=null===se[t.range].lines,a=[{product:"acid",points:t.acidRatio,colour:"var(--pw-acid-text)",unit:"pH/100 mL"},{product:"chlorine",points:t.chlorineRatio,colour:"var(--pw-chlorine-text)",unit:"mV/100 mL"}].filter(t=>t.points.length>0).map(t=>{var e;let i=Math.min(...t.points.map(t=>t.v)),o=Math.max(...t.points.map(t=>t.v));const a=.2*(o-i)||.1*Math.abs(o)||.5;i-=a,o+=a;const s=ne(i,o,3),n=s.length>1?Math.abs(s[1]-s[0]):Math.abs(o)||1,r=Math.min(Math.max(Math.ceil(-Math.log10(n)-1e-9),0),5),l=null===(e=this.entity(`${t.product}_response`))||void 0===e?void 0:e.attributes.unit_of_measurement;return{...t,lo:i,hi:o,ticks:s,decimals:r,unit:"string"==typeof l&&l?l:t.unit}});if(!a.length)return Q;const s={width:Math.max(this._width-34,200),height:130,left:44,right:a.length>1?40:8,top:8,bottom:20},{width:n,height:r,left:l,right:d,top:p,bottom:c}=s,h=n-l-d,u=r-p-c,g=t=>l+Math.min(Math.max((t-i.start)/(i.end-i.start),0),1)*h,m=this._timeTicks(i,t.range,h),_=this._hover,f=a.map((t,e)=>{var a;const s=e=>p+u-(e-t.lo)/(t.hi-t.lo)*u;let n="";t.points.forEach((t,e)=>{const i=g(t.t).toFixed(1),a=s(t.v).toFixed(1);n+=e?o?`H${i} V${a} `:`L${i} ${a} `:`M${i} ${a} `});const r=t.points[t.points.length-1],l=g(o?i.end:r.t);o&&(n+=`H${l.toFixed(1)}`);const d=null===_?null:o?null!==(a=Pt(t.points,_))&&void 0!==a?a:t.points[0]:Ct(t.points,_);return{...t,y:s,d:n,endX:l,endY:s(r.v),at:d,right:e>0}});return Z`<div class="panel chart ratio">
      <div class="chart-head">
        <span class="label">${Vt(e,"ratio")}</span>
        <span class="chart-legend">
          ${f.map(t=>Z`<span class="ratio-legend ${t.product}"
                ><i class="key" style="background:${t.colour}"></i>${this._ratioLegend(t.product)}</span
              >`)}
        </span>
      </div>
      <div class="chart-body">
        <svg
          width=${n}
          height=${r}
          viewBox="0 0 ${n} ${r}"
          @pointermove=${t=>this._pointer(t,s,i)}
          @pointerdown=${t=>this._pointer(t,s,i)}
          @pointerleave=${()=>this._hover=null}
        >
          ${f.map(t=>t.ticks.map(i=>K`${t.right?Q:K`<line class="grid-line" x1=${l} x2=${l+h} y1=${t.y(i)} y2=${t.y(i)} />`}
                  <text class="axis" style="fill:${t.colour}" x=${t.right?l+h+6:l-6} y=${t.y(i)+3.5} text-anchor=${t.right?"start":"end"}>${Gt(e,i,t.decimals)}</text>`))}
          ${m.map(t=>K`<line class="grid-line x" x1=${g(t.t)} x2=${g(t.t)} y1=${p} y2=${p+u} />
                <text class="axis" x=${g(t.t)} y=${r-5} text-anchor="middle">${t.label}</text>`)}
          ${f.map(t=>K`<path class="line ratio-line ${t.product}" d=${t.d} stroke=${t.colour} />
                <circle class="ratio-end" cx=${t.endX} cy=${t.endY} r="3" fill=${t.colour} />`)}
          ${null!==_?K`<line class="cross" x1=${g(_)} x2=${g(_)} y1=${p} y2=${p+u} />
                ${f.map(t=>t.at?K`<circle class="cross-dot" cx=${g(o?_:t.at.t)} cy=${t.y(t.at.v)} r="4" stroke=${t.colour} />`:Q)}`:Q}
        </svg>
        ${null!==_?Z`<div class="tip ${g(_)>n/2?"left":""}" style="left:${g(_)}px">
              <b>${this._formatTime(_,t.range)}</b>
              ${f.map(t=>t.at?Z`<span><i class="key" style="background:${t.colour}"></i>${Vt(e,t.product)}
                      ${Gt(e,t.at.v,t.decimals)} ${t.unit}</span>`:Q)}
            </div>`:Q}
      </div>
    </div>`}_doseTip(t,e){const i=this._lang,o=[`${Vt(i,"dose")} ${Gt(i,t.v,0)} mL`];if(t.origin){const e=`origin_${t.origin}`,a=Vt(i,e);o.push(a===e?t.origin:a)}if("number"==typeof t.response&&Number.isFinite(t.response)){const a=t.response>0?"+":t.response<0?"−":"±";o.push("acid"===e?`${a}${Gt(i,Math.abs(t.response),2)} pH`:`${a}${Gt(i,Math.abs(t.response),0)} mV`)}return Z`<span><i class="key dose-key ${e} ${t.logged?"drop":""}"></i>${o.join(" · ")}</span>`}_barsPanel(t,e,i,o,a,s,n,r,l=!1){const d=this._lang,p=Math.max(this._width-34,200),c=this._width>=560,h=r&&c?Math.floor((p-12)/2)-26:p,u=130,g=38,m=h-g-8,_=102,f=a.flatMap(t=>t.points),b=1.12*Math.max(...f.map(t=>t.v),0)||1,v=t=>g+(t-e.start)/(e.end-e.start)*m,w=t=>110-t/b*_,$=ne(0,b,3),x=re($),y=Math.max(i/(e.end-e.start)*m,2),k=Math.max(.72*y/a.length,1),S=this._timeTicks(e,o,m);return Z`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${t}</span>
        <span class="chart-legend">
          ${a.map(t=>Z`<span><i class="key" style="background:${t.colour}"></i>${t.label}
                <b>${this._amount((t=>{const e=t.reduce((t,e)=>t+e.v,0);return l?t.length?e/t.length:0:e})(t.points),n,s)}</b></span>`)}
        </span>
      </div>
      <div class="chart-body">
        <svg width=${h} height=${u} viewBox="0 0 ${h} ${u}">
          ${$.map(t=>K`<line class="grid-line" x1=${g} x2=${g+m} y1=${w(t)} y2=${w(t)} />
                <text class="axis" x=${32} y=${w(t)+3.5} text-anchor="end">${Gt(d,t,x)}</text>`)}
          ${S.map(t=>K`<text class="axis" x=${v(t.t)+(i===ie?y/2:0)} y=${125} text-anchor="middle">${t.label}</text>`)}
          ${a.map((t,a)=>t.points.filter(t=>t.v>0&&t.t+i>e.start).map(e=>{const i=v(e.t)+.14*y+a*k;return i<37||i>g+m-1?Q:K`<rect class="bar" x=${i} y=${w(e.v)} width=${Math.max(k-1,1)} height=${Math.max(110-w(e.v),1)} rx=${Math.min(k/3,3)} fill=${t.colour}>
                  <title>${this._formatTime(e.t,"24h"===o?"24h":"1y")}: ${Gt(d,e.v,n)}${s}</title>
                </rect>`}))}
          ${f.every(t=>t.v<=0)?K`<text class="axis" x=${g+m/2} y=${59} text-anchor="middle">${Vt(d,"no_data")}</text>`:Q}
        </svg>
      </div>
    </div>`}_amount(t,e,i){return" mL"===i&&t>=1e4?`${Gt(this._lang,t/1e3,1)} L`:`${Gt(this._lang,t,e)}${i}`}_consumptionPanel(t){const e=this._lang,i=se[t.range];return this._barsPanel(Vt(e,"consumption"),t.barSpan,i.barMs,t.range,[{points:t.acidUse,colour:"var(--pw-acid)",label:Vt(e,"acid")},{points:t.chlorineUse,colour:"var(--pw-chlorine)",label:Vt(e,"chlorine")}]," mL",0,this._show("show_filtration"))}_filtrationPanel(t){const e=this._lang,i=se[t.range];return this._barsPanel(Vt(e,"filtration_hours"),t.filtrationSpan,"week"===i.filtration?7*ie:ie,"24h"===t.range?"7d":t.range,[{points:t.filtration,colour:"var(--pw-accent)",label:Vt(e,"average")}]," h",1,this._show("show_consumption"),!0)}}le.properties={...Zt.properties,_range:{state:!0},_data:{state:!0},_hover:{state:!0},_width:{state:!0},_busy:{state:!0}},le.styles=[te,h`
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
      ${Kt("(min-width: 560px)","pw-wide",[[".bars-row","grid-template-columns:repeat(auto-fit, minmax(0, 1fr))"]])}
      .bars-row .chart:last-child,
      .bars-row .chart {
        margin-bottom: 0;
      }
      ${Kt("(max-width: 559px)","pw-narrow",[[".bars-row .chart:first-child:not(:last-child)","margin-bottom:12px"]])}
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
      .ratio-end {
        stroke: none;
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
      ${Jt([[".chart-legend > span","right",12],[".chart-legend span > *:first-child","right",5],[".tip span > *:first-child","right",5],[".tip > * + *","top",2]])}
    `];const de=["show_pool","show_gauges","show_sparklines","show_timeline","show_bottles","show_probes","show_tasks","show_care","show_explanation","show_weather","show_pump_button"],pe=["off","simple","full"],ce=["auto","full","light","off"],he=["show_ph","show_orp","show_temperature","show_consumption","show_filtration","show_ratio"],ue=["24h","7d","30d","1y"],ge=["auto","es","en"];class me extends mt{constructor(){super(...arguments),this._config={},this._asked=!1,this.withDosing=!1}setConfig(t){this._config={...t}}willUpdate(){var t;this.hass&&!this._asked&&(this._asked=!0,(t=this.hass,t.callWS({type:"poolwise/entries"})).then(t=>this._entries=t).catch(()=>this._entries=[]))}_set(t,e){const i={...this._config};""===e||null==e?delete i[t]:i[t]=e,"language"===t&&"auto"===e&&delete i[t],t.startsWith("show_")&&!0===e&&delete i[t],"dosing_animation"===t&&"simple"===e&&delete i[t],"force_animation"===t&&!1===e&&delete i[t],"background_effects"===t&&"auto"===e&&delete i[t],this._config=i,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:i},bubbles:!0,composed:!0}))}get _lang(){return It(this.hass,this._config.language)}_entrySelector(){const t=this.hass,e=this._lang,i=Vt(e,"ed_entry");if(customElements.get("ha-selector"))return Z`<ha-selector
        .hass=${t}
        .selector=${{config_entry:{integration:"poolwise"}}}
        .value=${this._config.entry_id}
        .label=${i}
        .required=${!1}
        @value-changed=${t=>{t.stopPropagation(),this._set("entry_id",t.detail.value)}}
      ></ha-selector>`;const o=this._entries||[];return Z`<label class="field">
      <span>${i}</span>
      <select
        @change=${t=>this._set("entry_id",t.target.value)}
      >
        <option value="" ?selected=${!this._config.entry_id}>
          ${1===o.length?`${o[0].title} ${Vt(e,"ed_only_entry")}`:"—"}
        </option>
        ${o.map(t=>Z`<option value=${t.entry_id} ?selected=${t.entry_id===this._config.entry_id}>
              ${t.title}
            </option>`)}
      </select>
    </label>`}render(){if(!this.hass)return Z``;const t=this._lang,e=this._config;return Z`<div class="form">
      ${this._entrySelector()}
      <label class="field">
        <span>${Vt(t,"ed_title")}</span>
        <input
          type="text"
          .value=${e.title||""}
          @change=${t=>this._set("title",t.target.value.trim())}
        />
      </label>
      <label class="field">
        <span>${Vt(t,"ed_theme")}</span>
        <select @change=${t=>this._set("theme",t.target.value)}>
          <option value="glass" ?selected=${"auto"!==e.theme}>${Vt(t,"ed_theme_glass")}</option>
          <option value="auto" ?selected=${"auto"===e.theme}>${Vt(t,"ed_theme_auto")}</option>
        </select>
      </label>
      <label class="field">
        <span>${Vt(t,"ed_language")}</span>
        <select @change=${t=>this._set("language",t.target.value)}>
          ${ge.map(i=>Z`<option
                value=${i}
                ?selected=${(ge.includes(e.language)?e.language:"auto")===i}
              >
                ${Vt(t,`ed_language_${i}`)}
              </option>`)}
        </select>
      </label>
      ${this.withRange?Z`<label class="field">
            <span>${Vt(t,"ed_range")}</span>
            <select @change=${t=>this._set("range",t.target.value)}>
              ${ue.map(i=>Z`<option value=${i} ?selected=${(e.range||"24h")===i}>
                    ${Vt(t,`range_${i}`)}
                  </option>`)}
            </select>
          </label>`:Q}
      ${this.withDosing?Z`<label class="field">
              <span>${Vt(t,"ed_dosing_animation")}</span>
              <select
                @change=${t=>this._set("dosing_animation",t.target.value)}
              >
                ${pe.map(i=>Z`<option
                      value=${i}
                      ?selected=${(pe.includes(e.dosing_animation)?e.dosing_animation:"simple")===i}
                    >
                      ${Vt(t,`ed_anim_${i}`)}
                    </option>`)}
              </select>
            </label>
            <label class="check">
              <input
                type="checkbox"
                .checked=${!0===e.force_animation}
                @change=${t=>this._set("force_animation",t.target.checked)}
              />
              <span>${Vt(t,"ed_force_animation")}</span>
            </label>`:Q}
      <label class="field">
        <span>${Vt(t,"ed_background_effects")}</span>
        <select
          @change=${t=>this._set("background_effects",t.target.value)}
        >
          ${ce.map(i=>Z`<option
                value=${i}
                ?selected=${(ce.includes(e.background_effects)?e.background_effects:"auto")===i}
              >
                ${Vt(t,`ed_effects_${i}`)}
              </option>`)}
        </select>
      </label>
      <fieldset>
        <legend>${Vt(t,"ed_sections")}</legend>
        ${this.sections.map(i=>Z`<label class="check">
              <input
                type="checkbox"
                .checked=${!1!==e[i]}
                @change=${t=>this._set(i,t.target.checked)}
              />
              <span>${Vt(t,`ed_${i}`)}</span>
            </label>`)}
      </fieldset>
    </div>`}}me.properties={hass:{attribute:!1},_config:{state:!0},_entries:{state:!0}},me.styles=h`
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
  `;class _e{constructor(t){this._changed=t,this.step=0,this.settled=!1,this._running=!1,this._slowWindows=0}reset(){this.stop(),this.step=0,this.fps=void 0,this.settled=!1,this._slowWindows=0}run(t){this._running||this.settled||this.step>=t||(this._running=!0,this._slowWindows=0,this._timer=window.setTimeout(()=>this._sample(t),5e3))}stop(){this._running=!1,void 0!==this._timer&&window.clearTimeout(this._timer),void 0!==this._frame&&window.cancelAnimationFrame(this._frame),this._timer=void 0,this._frame=void 0}_sample(t){this._timer=void 0;const e=[];let i=0,o=0;const a=s=>{this._running&&(i?e.push(s-o):i=s,o=s,s-i<3e3?this._frame=window.requestAnimationFrame(a):(this._frame=void 0,this._judge(e,t)))};this._frame=window.requestAnimationFrame(a)}_judge(t,e){const i=document.hidden?void 0:function(t){if(t.length<3)return;const e=[...t].sort((t,e)=>t-e),i=e[Math.floor(e.length/2)];return i>0?1e3/i:void 0}(t);return void 0===i?(this._running=!1,void this.run(e)):(this.fps=Math.round(i),(t=>t<27)(i)?(this._slowWindows+=1,void(this._slowWindows<2?this._sample(e):(this._running=!1,this.step+=1,this._changed(),this.run(e)))):(this._running=!1,this.settled=!0,void this._changed()))}}const fe=36e5,be=24*fe,ve=new Set(["dosing","dose_requested"]),we=new Set(["mixing","pump_off","waiting_flow"]),$e=["acid","chlorine"],xe=[0,1,2,3,4,5,6],ye=[0,1,2,3,4],ke={acid:{bubbles:374,x:346,y:93},chlorine:{bubbles:352,x:370,y:97}},Se={sunny:"M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM12 1v3M12 20v3M1 12h3M20 12h3M4.200 4.200l2.100 2.100M17.700 17.700l2.100 2.100M4.200 19.800l2.100-2.100M17.700 6.300l2.100-2.100","clear-night":"M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z",cloudy:"M7 19a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 9.500a4.750 4.750 0 0 1-.500 9.500H7z",partlycloudy:"M8 5a4 4 0 0 1 7.500 1.500M8 5 6.500 3.500M12 2v1.500M3.500 8H5M8 20a4 4 0 0 1-.500-7.970A5.500 5.500 0 0 1 18 11.500a4.250 4.250 0 0 1-.500 8.500H8z",rainy:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 18l-1 3M12 18l-1 3M16 18l-1 3",snowy:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 19h.010M12 19h.010M16 19h.010M10 22h.010M14 22h.010",lightning:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM13 12l-3 5h4l-3 5",fog:"M7 13a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 3.500a4.750 4.750 0 0 1-.500 9.500H7zM4 17h16M6 21h12",windy:"M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8a2.500 2.500 0 1 1-2.500 2.500"},Ae={pouring:"rainy",hail:"rainy","snowy-rainy":"snowy","lightning-rainy":"lightning","windy-variant":"windy",exceptional:"cloudy"};function Me(t){const e=new Date(t);return`${String(e.getHours()).padStart(2,"0")}:${String(e.getMinutes()).padStart(2,"0")}`}function Pe(t,e,i){let o=`M0 ${t}`;for(let t=0;t<800;t+=i)o+=` q ${i/4} ${-e} ${i/2} 0 t ${i/2} 0`;return`${o} V 170 H 0 Z`}const Ce=[Pe(44,7,200),Pe(50,5,160),Pe(56,4,100)];function Ee(t,e,i,o){const a=o*Math.PI/180;return[t+i*Math.cos(a),e+i*Math.sin(a)]}function ze(t,e,i,o,a){const[s,n]=Ee(t,e,i,o),[r,l]=Ee(t,e,i,a),d=a-o>180?1:0;return`M ${s.toFixed(2)} ${n.toFixed(2)} A ${i} ${i} 0 ${d} 1 ${r.toFixed(2)} ${l.toFixed(2)}`}class He extends Zt{constructor(){super(...arguments),this._history={at:0,ph:[],orp:[],pump:[]},this._visible=!0,this._onScreen=!0,this._detail=null,this._logging=null,this._logValue="",this._logError=!1,this._pump=null,this._pumpError=!1,this._animating=!1,this._dosing=!1,this._wasDosing=!1,this._meter=new _e(()=>this.requestUpdate()),this._reported="",this._onVisibility=()=>this._syncVisible(),this._fetching=!1,this._settled=!1,this.breakpoints={wide:620,narrow:380}}static getConfigElement(){return document.createElement("poolwise-card-editor")}static getStubConfig(){return{theme:"glass"}}setConfig(t){if(!t)throw new Error("Invalid configuration");this._config={...t}}getCardSize(){return 9}getGridOptions(){return{columns:12,min_columns:4,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>{this._maybeFetchHistory(),this._visible&&this.requestUpdate()},6e4),"IntersectionObserver"in window&&(this._observer=new IntersectionObserver(t=>{this._onScreen=t.some(t=>t.isIntersecting),this._syncVisible()}),this._observer.observe(this)),document.addEventListener("visibilitychange",this._onVisibility),this._syncVisible(),this._settled=!1,this._settle=window.setTimeout(()=>{this._settled=!0,this.requestUpdate()},3e3)}willUpdate(t){super.willUpdate(t),this._pump&&this._pumpAction()!==this._pump&&(this._pump=null)}updated(t){var e;const i=this._settled&&this._show("show_pool")&&"full"===this.effects()&&"full"!==(null===(e=this._config)||void 0===e?void 0:e.background_effects);if(this._visible&&this._pool&&i&&function(){if(Lt||!0===Ht)return;if(!1===Ht)return;Lt=!0;const t=[];let e=0,i=0;const o=a=>{e?t.push(a-i):e=a,i=a,a-e<2e3?window.requestAnimationFrame(o):(Lt=!1,!document.hidden&&t.length&&(t.sort((t,e)=>t-e),Ht=t[Math.floor(t.length/2)]>40,Ht&&Dt.forEach(t=>t())))};window.requestAnimationFrame(o)}(),this._dosing&&!this._wasDosing){const t=this._meter.step>0;this._meter.reset(),t&&this.requestUpdate()}this._wasDosing=this._dosing;const o=this._steps();if(this._settled&&this._visible&&this._animating&&o>0?this._meter.run(o):this._meter.stop(),this._report(),t.has("_pump")){const e=this._pump?".pump-dialog .back":t.get("_pump")?"button.pump-chip":null,i=e?this.renderRoot.querySelector(e):null;i&&i.focus()}}_syncVisible(){const t=this._onScreen&&!document.hidden;t!==this._visible&&(this._visible=t)}disconnectedCallback(){var t;super.disconnectedCallback(),window.clearInterval(this._timer),window.clearTimeout(this._settle),this._meter.stop(),null===(t=this._observer)||void 0===t||t.disconnect(),document.removeEventListener("visibilitychange",this._onVisibility)}poolReady(){this._history={at:0,ph:[],orp:[],pump:[]},this._maybeFetchHistory()}_show(t){var e;return!1!==(null===(e=this._config)||void 0===e?void 0:e[t])}_maybeFetchHistory(){if(!this.hass||!this._pool||this._fetching)return;const t=Date.now();if(t-this._history.at<3e5)return;const e=this._pool,i=e.entities.ph,o=e.entities.orp,a=e.entities.pump_running,s=new Date(t-24*fe);this._fetching=!0,xt(this.hass,[i,o,a],s,new Date(t)).then(e=>{const n={start:s.getTime(),end:t};this._history={at:t,ph:St(yt(e[i]),n,144),orp:St(yt(e[o]),n,144),pump:kt(e[a],t)}}).catch(()=>{this._history={...this._history,at:t}}).finally(()=>{this._fetching=!1})}renderCard(){if(!this._config||!this.hass)return Z``;if(!this._pool)return Z`<ha-card>
        <div class="message">
          ${this._failed?Z`<b>${Vt(this._lang,"error")}</b>${Vt(this._lang,"error_hint")}`:Vt(this._lang,"loading")}
        </div>
      </ha-card>`;const t=this._show("show_gauges"),e=this._animation();return Z`<ha-card
      class="anim-${e.level} ${e.still?"anim-still":""} ${e.reduced?"anim-reduced":""} ${this._visible?"":"paused"}"
    >
      ${this._renderHeader()}
      <div class="layout">
        ${this._show("show_pool")?this._renderPool():Q}
        ${t?Z`<div class="gauges">
              ${this._renderGauge("ph","acid")}${this._renderGauge("orp","chlorine")}
            </div>`:Q}
        ${this._show("show_timeline")?this._renderTimeline():Q}
        ${this._show("show_bottles")?this._renderBottles():Q}
        ${this._show("show_tasks")?this._renderTasks():Q}
        ${this._show("show_probes")?this._renderProbes():Q}
        ${this._show("show_care")?this._renderCare():Q}
        ${this._show("show_explanation")?this._renderExplanation():Q}
      </div>
    </ha-card>`}_renderHeader(){var t,e;const i=this._lang,o=this.entity("filtration_status"),a="boost"===(null==o?void 0:o.state)?"warn":"running"===(null==o?void 0:o.state)?"accent":"pending"===(null==o?void 0:o.state)?"":"ok";return Z`<div class="header">
      <svg class="logo" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M2 16c1.7 0 1.7 1.5 3.3 1.5S7 16 8.700 16s1.700 1.500 3.300 1.500S13.700 16 15.300 16s1.700 1.500 3.400 1.500S20.300 16 22 16M2 20c1.700 0 1.700 1.500 3.300 1.500S7 20 8.700 20s1.700 1.500 3.300 1.500 1.700-1.500 3.300-1.500 1.700 1.500 3.400 1.500S20.300 20 22 20"
        />
        <path d="M12 3c2.600 3 4 5 4 7a4 4 0 0 1-8 0c0-2 1.400-4 4-7z" />
      </svg>
      <div class="title">${(null===(t=this._config)||void 0===t?void 0:t.title)||(null===(e=this._pool)||void 0===e?void 0:e.title)||"PoolWise"}</div>
      ${this.on("interlock_alarm")?Z`<span class="chip bad">${this._alarmIcon()}${Vt(i,"interlock")}</span>`:Q}
      ${this.on("urgency")?Z`<span class="chip warn"><span class="dot"></span>${Vt(i,"urgency")}</span>`:Q}
      ${o?Z`<span class="chip ${a}"
            ><span class="dot"></span>${this.stateText("filtration_status")}</span
          >`:Q}
    </div>`}_alarmIcon(){return Z`<svg class="alarm-icon" viewBox="0 0 24 24" role="img" aria-label=${Vt(this._lang,"alarm")}>
      <path d=${"M12 2 1 21h22L12 2zm-1 7h2v6h-2V9zm0 8h2v2h-2v-2z"} />
    </svg>`}_hasPump(t){var e,i,o;return!1!==(null===(o=null===(i=null===(e=this._pool)||void 0===e?void 0:e.settings.dosing)||void 0===i?void 0:i[t])||void 0===o?void 0:o.pump)}_hasBottle(t){var e,i,o;return!1!==(null===(o=null===(i=null===(e=this._pool)||void 0===e?void 0:e.settings.dosing)||void 0===i?void 0:i[t])||void 0===o?void 0:o.bottle)}_requested(){var t;const e=null===(t=this._config)||void 0===t?void 0:t.dosing_animation;return"off"===e||"full"===e?e:"simple"}_steps(){var t;const e=this._requested();return"off"===e||zt()||!0===(null===(t=this._config)||void 0===t?void 0:t.force_animation)?0:"full"===e?3:2}_animation(){let t=this._requested();if("off"===t)return{level:t,still:!1,reduced:!1};if(zt())return{level:"simple",still:!0,reduced:!1};const e=this._steps();let i=Math.min(this._meter.step,e);return"full"===t&&i>0&&(t="simple",i-=1),{level:t,still:i>=2,reduced:1===i}}_applied(){const t=this._animation();return"off"===t.level?"off":t.still?"still":t.reduced?`${t.level}-reduced`:t.level}_report(){if(!this._config||!this._pool)return;const t=this._requested(),e=this._applied(),i=this._meter.fps;let o="not-measured";"off"===t?o="off":zt()?o="reduced-motion":!0===this._config.force_animation?o="forced":this._meter.step>0?o="slow-frames":this._meter.settled&&(o="measured"),this.setAttribute("data-animation-requested",t),this.setAttribute("data-animation-applied",e),this.setAttribute("data-animation-reason",o),void 0===i?this.removeAttribute("data-animation-fps"):this.setAttribute("data-animation-fps",String(i));const a=`requested=${t} applied=${e} reason=${o} fps=${null!=i?i:"-"}`;(void 0!==i||e!==t)&&a!==this._reported&&(this._reported=a,console.info(`PoolWise card: dose animation ${a}`))}_dose(t){var e,i,o;if(!this._hasPump(t))return{kind:"idle"};const a=this.entity(`${t}_dose`),s="acid"===t?null===(e=this._pool)||void 0===e?void 0:e.sources.acid_pump_state:null===(i=this._pool)||void 0===i?void 0:i.sources.chlorine_pump_state,n=!0===$t(this.hass,s);if("no_flow"===(null==a?void 0:a.state)||n&&!1===this.on("pump_running"))return{kind:"no_flow",sensor:a};if("dosing"===(null==a?void 0:a.state)||n)return{kind:"dosing",sensor:a};if(!a){const e=null===(o=this.entity(`${t}_status`))||void 0===o?void 0:o.state;return{kind:e&&ve.has(e)?"dosing":"idle"}}const r=a.attributes.last_dose;if(r&&"object"==typeof r){const t=this._age(r.ended_at);if(null!==t&&t<18e5)return{kind:"last",sensor:a,last:r}}return{kind:"idle",sensor:a}}_amount(t,e="mL",i=1e3){const o=this._lang,a=t>=i;return"g"===e?a?`${Gt(o,t/1e3,1)} kg`:`${Gt(o,t,0)} g`:a?`${Gt(o,t/1e3,1)} L`:`${Gt(o,t,0)} mL`}_response(t,e){if("number"!=typeof e||!Number.isFinite(e))return null;const i=e>0?"+":e<0?"−":"±",o=Math.abs(e);return"acid"===t?`${i}${Gt(this._lang,o,2)} pH`:`${i}${Gt(this._lang,o,0)} mV`}_toggleDetail(t){this._detail=this._detail===t?null:t,this._detail&&(this._pump=null)}_pumpAction(){if(!this._show("show_pump_button"))return null;if(!0===this.on("boost_active")&&this.eid("cancel_boost"))return"cancel";const t=this.on("pump_running");return!0===t?"reason":!1===t&&this.eid("boost")?"start":null}_togglePump(){this._pumpError=!1,this._pump=this._pump?null:this._pumpAction(),this._pump&&(this._detail=null)}_pumpKey(t){"Escape"!==t.key&&"Esc"!==t.key||(t.stopPropagation(),this._pump=null)}_confirmPump(){const t=this._pump;if(!this.hass||!t||"reason"===t||t!==this._pumpAction())return;const e=this.eid("cancel"===t?"cancel_boost":"boost");e&&(this._pumpError=!1,Promise.resolve(this.hass.callService("button","press",{entity_id:e})).then(()=>{this._pump===t&&(this._pump=null)}).catch(()=>{this._pumpError=!0}))}_boostHours(){const t=this.value("boost_duration");return null===t?null:Gt(this._lang,t,t%1?1:0)}_boostLeft(){var t;const e=null===(t=this.entity("boost_end"))||void 0===t?void 0:t.state;if(!0!==this.on("boost_active")||!e)return"";const i=Math.max(0,Math.round((Date.parse(e)-Date.now())/6e4));return Number.isFinite(i)?i>=60?`${Math.floor(i/60)} h ${String(i%60).padStart(2,"0")} min`:`${i} min`:""}_renderPumpDialog(t){const e=this._pump;if(!e)return Q;const i=this._lang;let o,a,s=null;if("start"===e){const t=this._boostHours();o=null!==t?Vt(i,"pump_start_question",{hours:t}):Vt(i,"pump_start_question_plain"),a=Z`<p class="note">${Vt(i,"pump_start_note")}</p>`,s=Vt(i,"pump_start")}else if("cancel"===e){const t=this._boostLeft();o=Vt(i,"pump_cancel_question"),a=Z`<p class="note">
        ${t?Z`${Vt(i,"boost_left",{time:t})}. `:Q}${Vt(i,"pump_cancel_note")}
      </p>`,s=Vt(i,"boost_cancel")}else{const e=this.stateText("filtration_status"),s=this.entity("explanation"),n=s?String(s.attributes.text||s.state):"";o=e?`${t} · ${e}`:t,a=Z`${n?Z`<p class="reason">${n}</p>`:Q}
        <p class="note">${Vt(i,"pump_reason_note")}</p>`}return Z`<div
      class="pump-dialog ${e}"
      role="dialog"
      aria-label=${o}
      @keydown=${this._pumpKey}
    >
      <div class="dialog-body">
        <b>${o}</b>
        ${a}
        ${this._pumpError?Z`<p class="failed">${this._alarmIcon()}${Vt(i,"pump_failed")}</p>`:Q}
      </div>
      <div class="dialog-actions">
        <button type="button" class="dialog-button back" @click=${()=>this._pump=null}>
          ${Vt(i,s?"pump_back":"pump_close")}
        </button>
        ${s?Z`<button type="button" class="dialog-button confirm" @click=${this._confirmPump}>
              ${s}
            </button>`:Q}
      </div>
    </div>`}_mixing(t){const e=this.entity(`${t}_status`),i=null==e?void 0:e.attributes.mixing_dose;if(!e||!i||"object"!=typeof i)return null;if(!we.has(e.state))return null;const o=Date.parse(i.ended_at),a=Number(e.attributes.mixing_minutes_left);return Number.isFinite(o)&&Number.isFinite(a)?{time:Me(o),minutes:Math.max(Math.ceil(a),0),paused:!0===e.attributes.mixing_paused}:null}_renderPill(t,e){var i,o;const a=this._lang,s=Vt(a,t),n=this._detail===t,r=()=>this._toggleDetail(t),l="idle"===e.kind||"last"===e.kind?this._mixing(t):null;if(l){const e=l.paused?"pill_paused":l.minutes>0?"pill_mixing":"pill_settle";return Z`<button class="chip pill mixing ${t}" aria-expanded=${n} @click=${r}>
        <span class="swatch ${t}"></span>${Vt(a,e,{product:s,time:l.time,minutes:l.minutes})}
      </button>`}if("idle"===e.kind)return Q;const d=null!==(o=null===(i=e.sensor)||void 0===i?void 0:i.attributes)&&void 0!==o?o:{};if("no_flow"===e.kind)return Z`<button class="chip pill bad ${t}" aria-expanded=${n} @click=${r}>
        ${this._alarmIcon()}${Vt(a,"dose_no_flow")} · ${s}
      </button>`;if("last"===e.kind){const i=e.last,o=this._response(t,i.response);return Z`<button class="chip pill last ${t}" aria-expanded=${n} @click=${r}>
        ${Vt(a,"dose_last",{product:s.toLowerCase(),volume:this._amount(Number(i.volume_ml)||0),time:Me(Date.parse(i.ended_at))})}${o?Z` · <b>${o}</b>`:Q}
      </button>`}const p=Number(d.volume_ml),c=Number(d.target_ml),h=Number(d.remaining_minutes);let u=s;return e.sensor&&null!=d.volume_ml&&Number.isFinite(p)&&(u=null!=d.target_ml&&Number.isFinite(c)&&c>0?Vt(a,"dose_progress",{product:s,done:Gt(a,p,0),target:Gt(a,c,0)}):Vt(a,"dose_volume",{product:s,done:Gt(a,p,0)}),null!=d.remaining_minutes&&Number.isFinite(h)&&(u+=` · ${Vt(a,"dose_minutes",{minutes:Math.max(Math.ceil(h),0)})}`)),Z`<button class="chip pill dose ${t}" aria-expanded=${n} @click=${r}>
      <span class="dot"></span>${u}
    </button>`}_renderDetail(t,e){var i,o,a;if(this._detail!==t||"idle"===e.kind)return Q;const s=this._lang,n="last"===e.kind?e.last:null!==(o=null===(i=e.sensor)||void 0===i?void 0:i.attributes)&&void 0!==o?o:{},r=(t,e)=>{if("string"!=typeof e||!e)return null;const i=`${t}_${e}`,o=Vt(s,i);return o===i?e:o},l=r("origin",n.origin),d=r("mode",null===(a=e.sensor)||void 0===a?void 0:a.attributes.mode),p=Date.parse(n.started_at),c=Date.parse(n.ended_at),h=[];return l&&h.push([Vt(s,"dose_origin"),l]),Number.isFinite(p)&&h.push([Vt(s,"dose_started"),Me(p)]),"last"===e.kind&&Number.isFinite(c)&&h.push([Vt(s,"dose_ended"),Me(c)]),d&&"last"!==e.kind&&h.push([Vt(s,"dose_mode"),d]),h.length?Z`<div class="dose-detail ${t}">
      <b>${Vt(s,t)}</b>
      ${h.map(([t,e])=>Z`<span><i>${t}</i> ${e}</span>`)}
    </div>`:Q}_renderWeather(){var t,e;if(!this._show("show_weather"))return Q;const i=this._lang,o=this._pool,a=this.eid("air_temperature")?this.value("air_temperature"):wt(this.hass,o.sources.air_temperature),s=this.value("uv_index"),n=null===(t=vt(this.hass,o.sources.weather))||void 0===t?void 0:t.state,r=n?Se[null!==(e=Ae[n])&&void 0!==e?e:n]:void 0;if(null===a&&null===s&&!r)return Q;const l=[];return null!==a&&l.push(Z`<span>${Vt(i,"air")} ${Gt(i,a,1)} °C</span>`),null!==s&&l.push(Z`<span>${Vt(i,"uv")} ${Gt(i,s,s%1?1:0)}</span>`),Z`<div class="weather">
      ${r?Z`<svg viewBox="0 0 24 24" aria-hidden="true"><path d=${r} /></svg>`:Q}
      ${l.map((t,e)=>e?Z` <span class="sep">·</span> ${t}`:t)}
    </div>`}_renderPool(){const t=this.hass,e=this._lang,i=this._pool,o=this.entity("water_temperature");let a=this.value("water_temperature");const s=!0===(null==o?void 0:o.attributes.stale),n=this.on("pump_running");let r=!1,l=null,d=!1;const p=this._validIn(i.settings.temperature_min_run);if(null===a){const o=wt(t,i.sources.water_temperature);null!==o?(a=o,r=!0,l=null!=p?p:Vt(e,!0===n?"not_validated":"no_flow")):l=p}else{const t=this._age(null==o?void 0:o.attributes.measured_at);null!==p&&(s||null!==t&&t>be)?l=p:null!==t&&t>be?(l=this._ago(t),d=s):s&&(l=Vt(e,"stale"),d=!0)}const c={acid:this._dose("acid"),chlorine:this._dose("chlorine")},h=this._animation();this._dosing="off"!==h.level&&$e.some(t=>"dosing"===c[t].kind||"no_flow"===c[t].kind),this._animating=this._dosing&&!h.still;const[u,g,m]=function(t){const e=null!=t?t:24,i=Math.min(Math.max((e-12)/20,0),1),o=214-44*i;return[`hsl(${o} 92% ${62+6*i}%)`,`hsl(${o+4} 88% ${42+6*i}%)`,`hsl(${o+10} 85% ${20+6*i}%)`]}(a),_=!0===this.on("boost_active"),f=this._boostHours(),b=this._boostLeft(),v=Vt(e,!0===n?"pump_on":!1===n?"pump_off":"pump_unknown"),w=Z`<svg class="fan ${n?"spin":""}" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm.500-9c4.500 0 4.600 3.600 2.200 4.800-1 .500-1.400 1.600-1.600 2.500.400.200.800.500 1.100.900 3.700-2 7.700-1.200 7.700 2.300 0 4.500-3.600 4.600-4.800 2.200-.500-1-1.600-1.400-2.500-1.600-.200.400-.500.800-.900 1.100 2 3.700 1.200 7.700-2.300 7.700-4.500 0-4.600-3.600-2.200-4.800 1-.500 1.400-1.600 1.600-2.500-.400-.200-.800-.500-1.100-.900-3.700 2-7.700 1.200-7.700-2.300 0-4.500 3.600-4.600 4.800-2.200.500 1 1.600 1.400 2.500 1.600.200-.400.500-.800.900-1.100-2-3.700-1.200-7.700 2.300-7.700z"
      />
    </svg>`;return Z`<div
      class="pool ${n?"running":""}"
      style="--pw-water-light:${u};--pw-water-mid:${g};--pw-water-deep:${m}"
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
        <g class="wave w1"><path d=${Ce[0]} fill="var(--pw-water-light)" opacity="0.35" /></g>
        <g class="wave w2"><path d=${Ce[1]} fill="var(--pw-water-mid)" opacity="0.7" /></g>
        <g class="wave w3"><path d=${Ce[2]} fill="url(#pw-depth)" /></g>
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
        ${$e.map(t=>this._renderDoser(t,c[t],h.level))}
      </svg>
      <div class="pool-overlay">
        <div class="temps">
          <div class="water-temp ${r?"raw":""}">
            <span class="big">${Gt(e,a,1)}</span><span class="unit">°C</span>
          </div>
          <div class="sub">
            ${Vt(e,"water")}${l?Z` · <span class=${d?"warn-text":"note-text"}>${l}</span>`:Q}
          </div>
          ${this._renderWeather()}
        </div>
        <div class="pool-bottom">
          ${$e.map(t=>this._renderDetail(t,c[t]))}
          <div class="pool-actions">
            ${this._pumpAction()?Z`<button
                  type="button"
                  class="chip ${n?"accent":""} pump-chip"
                  aria-haspopup="dialog"
                  aria-expanded=${null!==this._pump}
                  @click=${this._togglePump}
                >
                  ${w}${v}
                </button>`:Z`<span class="chip ${n?"accent":""} pump-chip">${w}${v}</span>`}
            ${$e.map(t=>this._renderPill(t,c[t]))}
            <button
              class="boost ${_?"active":""}"
              @click=${this._toggleBoost}
              ?disabled=${!this.eid(_?"cancel_boost":"boost")}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M13 2 4.500 13.500H11L10 22l8.500-11.500H12L13 2z" />
              </svg>
              <span>
                ${_?Vt(e,"boost_cancel"):null!==f?Vt(e,"boost_start",{hours:f}):Vt(e,"boost")}
                ${_&&b?Z`<small>${Vt(e,"boost_left",{time:b})}</small>`:Q}
              </span>
            </button>
          </div>
        </div>
        ${this._renderPumpDialog(v)}
      </div>
    </div>`}_age(t){const e="string"==typeof t?Date.parse(t):NaN;return Number.isFinite(e)?Math.max(Date.now()-e,0):null}_ago(t){const e=Math.floor(t/fe);return e>=72?Vt(this._lang,"ago_days",{days:Math.floor(e/24)}):Vt(this._lang,"ago_hours",{hours:e})}_validIn(t){var e;if(!t||!0!==this.on("pump_running"))return null;const i=this._age(null===(e=this.entity("pump_running"))||void 0===e?void 0:e.attributes.since);if(null===i)return null;const o=Math.ceil(t-i/6e4);return o>0?Vt(this._lang,"valid_in",{minutes:o}):null}_renderDoser(t,e,i){if("off"===i||!this._hasPump(t))return Q;const o="dosing"===e.kind||"no_flow"===e.kind,a="dosing"===e.kind,s=ke[t],n=26;return K`<g class="dosing ${t} ${o?"on":""} ${a?"flow":""}">
      ${"full"===i?K`<g class="doser">
            <path class="tube" d="M${s.x} ${34} V${s.y-9} Q${s.x} ${s.y} ${s.x+9} ${s.y} H${388}" />
            <rect class="trail" x=${318} y=${s.y-1.3} width="70" height="2.600" rx="1.300" />
            ${ye.map(t=>K`<circle class="drop d${t}" cx=${s.x} cy=${36} r="1.600" />`)}
            <circle class="halo" cx=${s.x} cy=${n} r="11" />
            <circle class="head" cx=${s.x} cy=${n} r="8" />
            <g class="rotor" style="transform-origin:${s.x}px ${n}px">
              ${[0,120,240].map(t=>{const[e,i]=Ee(s.x,n,4.6,t);return K`<circle class="roller" cx=${e.toFixed(2)} cy=${i.toFixed(2)} r="1.900" />`})}
            </g>
          </g>`:Q}
      <g class="bubbles">
        ${xe.map(t=>K`<circle class="bubble b${t}" cx=${s.bubbles+7*t%16-8} cy="104" r=${1.6+t%3*.9} />`)}
      </g>
    </g>`}_toggleBoost(){if(!this.hass)return;const t=!0===this.on("boost_active"),e=this.eid(t?"cancel_boost":"boost");e&&this.hass.callService("button","press",{entity_id:e})}_renderGauge(t,e){var i,o,a;const s=this._lang,n=null===(i=this._pool)||void 0===i?void 0:i.settings[t],r=this.entity(t);let l=this.value(t);const d="ph"===t?2:0,p=!1!==(null==r?void 0:r.attributes.valid_now);let c=!1,h=null;if(null===l||!p){const e=this._validIn(null===(o=this._pool)||void 0===o?void 0:o.settings.min_flow_minutes);if(null===l){const i=wt(this.hass,null===(a=this._pool)||void 0===a?void 0:a.sources[t]);null!==i?(l=i,c=!0,h=null!=e?e:Vt(s,!0===this.on("pump_running")?"not_validated":"no_flow")):h=e}else{const t=this._age(null==r?void 0:r.attributes.measured_at);h=null!=e?e:null!==t&&t>be?this._ago(t):null}}const u="ph"===t?this._history.ph:this._history.orp,g=60,m=58;let _=Q,f=Q,b=Q,v="none";if(n){const t=.08*(n.alarm_high-n.alarm_low),e=n.alarm_low-t,i=n.alarm_high+t,o=t=>150+240*Math.min(Math.max((t-e)/(i-e),0),1);_=K`<path class="band" d=${ze(g,m,46,o(n.band_low),o(n.band_high))} />`;const[a,s]=Ee(g,m,38,o(n.setpoint)),[r,d]=Ee(g,m,54,o(n.setpoint));if(b=K`<line class="setpoint" x1=${a} y1=${s} x2=${r} y2=${d} />`,null!==l){c||(v=l<n.alarm_low||l>n.alarm_high?"bad":l<n.band_low||l>n.band_high?"warn":"ok");const[t,e]=Ee(g,m,46,o(l));f=K`<circle class="marker-glow" cx=${t} cy=${e} r="9" /><circle class="marker" cx=${t} cy=${e} r="5" />`}}let w=Q;if(null!==l&&!c&&u.length>1){const e=Pt(u,Date.now()-fe);if(e){const i=l-e.v,o="ph"===t?.03:5;w=Z`<span class="trend" title="1 h">
          <svg viewBox="0 0 24 24" style="transform:rotate(${i>o?-40:i<-o?40:0}deg)" aria-hidden="true">
            <path d="M4 12h14m-5-6 6 6-6 6" />
          </svg>
          ${i>0?"+":i<0?"−":"±"}${Gt(s,Math.abs(i),d)}
        </span>`}}let $=this.stateText(`${e}_status`);const x=this._mixing(e);if(x){$=Vt(s,x.paused?"mixing_paused":x.minutes>0?"mixing_wait":"mixing_settle",{time:x.time,minutes:x.minutes})}const y=!0===this.on(`${e}_blocked`),k=!0===this.on(`${t}_alarm`),S=k||"bad"===v;return Z`<div class="panel gauge ${e} ${v} ${p?"":"invalid"} ${c?"raw":""}">
      <div class="gauge-top">
        <span class="gauge-name">
          <span class="label">${Vt(s,t)}</span>${S?this._alarmIcon():Q}
        </span>
        ${h?Z`<span class="flag">${h}</span>`:w}
      </div>
      <svg class="dial" viewBox="0 0 120 92" aria-hidden="true">
        <path class="track" d=${ze(g,m,46,150,390)} />
        ${_}${b}${f}
        <text class="reading" x=${g} y=${64} text-anchor="middle">${Gt(s,l,d)}</text>
        <text class="reading-unit" x=${g} y=${80} text-anchor="middle">
          ${"orp"===t?"mV":n?`${Vt(s,"setpoint")} ${Gt(s,n.setpoint,1)}`:""}
        </text>
      </svg>
      ${this._show("show_sparklines")?this._renderSparkline(u,n):Q}
      <div class="gauge-status ${y||k?"bad-text":""}">
        ${y||k?this._alarmIcon():Z`<span class="swatch ${e}"></span>`}
        <span class=${x&&!y?"wrap":"ellipsis"}
          >${Vt(s,e)}: ${y?Vt(s,"blocked"):null!=$?$:"—"}</span
        >
      </div>
      ${this._renderManual(e)}
    </div>`}_renderManual(t){var e;if(this._hasPump(t))return Q;const i=this._lang,o=Vt(i,t).toLowerCase(),a=this.entity(`${t}_suggested_dose`),s="g"===(null!==(e=null==a?void 0:a.attributes.unit)&&void 0!==e?e:null==a?void 0:a.attributes.unit_of_measurement)?"g":"mL",n=this.value(`${t}_suggested_dose`),r=Number(null==a?void 0:a.attributes.add_now);let l=Q;null!==n&&n>0?l=Z`<div class="suggest" title=${(null==a?void 0:a.attributes.safety_note)||""}>
        <b>${Vt(i,"suggest_add",{amount:this._amount(n,s,500),product:o})}</b>
        ${Number.isFinite(r)&&r>0?Z`<small>${Vt(i,"suggest_half",{amount:this._amount(r,s,500)})}</small>`:Q}
      </div>`:null!==n&&(l=Z`<div class="suggest"><small>${Vt(i,"suggest_none",{product:o})}</small></div>`);const d=this._logging===t;return Z`<div class="manual ${t}">
      ${l}
      ${d?Z`<form class="log" @submit=${e=>this._submitLog(e,t)}>
            <label>
              <span class="muted">${Vt(i,"log_volume")}</span>
              <input
                type="number"
                inputmode="decimal"
                min="0"
                step="any"
                required
                .value=${this._logValue}
                @input=${t=>this._logValue=t.target.value}
              />
              <span class="muted">${s}</span>
            </label>
            <button type="submit" class="small-button primary">${Vt(i,"log_confirm")}</button>
            <button type="button" class="small-button" @click=${()=>this._logging=null}>
              ${Vt(i,"log_cancel")}
            </button>
            ${this._logError?Z`<span class="bad-text small">${Vt(i,"log_failed")}</span>`:Q}
          </form>`:Z`<button
            class="small-button"
            @click=${()=>this._openLog(t,null!==n&&n>0?n:null)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z" /></svg>
            ${Vt(i,"log_dose")}
          </button>`}
    </div>`}_openLog(t,e){this._logging=t,this._logError=!1,this._logValue=null!==e?String(Math.round(e)):""}_submitLog(t,e){t.preventDefault();const i=Number(this._logValue.replace(",","."));this.hass&&this._pool&&Number.isFinite(i)&&!(i<=0)&&(this._logError=!1,this.hass.callService("poolwise","log_manual_dose",{config_entry_id:this._pool.entry_id,product:e,volume:i}).then(()=>{this._logging===e&&(this._logging=null)}).catch(()=>{this._logError=!0}))}_renderSparkline(t,e){const i=200,o=34;if(t.length<2)return Z`<svg class="spark" viewBox="0 0 ${i} ${o}" preserveAspectRatio="none"></svg>`;const a=Date.now(),s=a-24*fe;let n=Math.min(...t.map(t=>t.v)),r=Math.max(...t.map(t=>t.v));e&&(n=Math.min(n,e.band_low),r=Math.max(r,e.band_high));const l=.12*(r-n)||1;n-=l,r+=l;const d=t=>(t-s)/(a-s)*i,p=t=>o-(t-n)/(r-n)*o,c=t.map((t,e)=>`${e?"L":"M"}${d(t.t).toFixed(1)} ${p(t.v).toFixed(1)}`).join(" "),h=`${c} L${d(t[t.length-1].t).toFixed(1)} 34 L${d(t[0].t).toFixed(1)} 34 Z`;return Z`<svg class="spark" viewBox="0 0 ${i} ${o}" preserveAspectRatio="none" aria-hidden="true">
      ${e?K`<rect class="spark-band" x="0" width=${i} y=${p(e.band_high)} height=${Math.max(p(e.band_low)-p(e.band_high),0)} />`:Q}
      <path class="spark-area" d=${h} />
      <path class="spark-line" d=${c} />
    </svg>`}_planSlots(){var t,e;const i=null===(e=vt(this.hass,null===(t=this._pool)||void 0===t?void 0:t.sources.plan))||void 0===e?void 0:e.attributes.plan;if(!Array.isArray(i))return[];const o=[];for(const t of i){const e=Date.parse(null==t?void 0:t.start),i=Number(null==t?void 0:t.hours);!Number.isFinite(e)||!Number.isFinite(i)||i<=0||o.push({start:e,end:e+i*fe,grid:!0===t.grid})}return o}_renderTimeline(){var t;const e=this._lang,i=this._pool,o=Date.now(),a=Et(i.settings.day_start,0),s=function(t,e){const i=new Date(t-36e5*e);return i.setHours(0,0,0,0),i.getTime()+36e5*e}(o,a),n=s+24*fe,r=t=>Math.min(Math.max((t-s)/(n-s)*100,0),100),l=this.value("filtered_hours_today"),d=this.value("guaranteed_hours"),p=this.value("maximum_hours"),c=null===(t=this.entity("filtration_deadline"))||void 0===t?void 0:t.state;let h=c?Date.parse(c):NaN;Number.isFinite(h)||(h=s+(Et(i.settings.deadline,17)-a+24)%24*fe);const u=!0===this.on("pump_running"),g=this._history.pump.map(t=>({start:Math.max(t.start,s),end:Math.min(t.end>=this._history.at&&u?o:t.end,o)})).filter(t=>t.end>t.start),m=this._planSlots().filter(t=>t.end>o&&t.start<n),_=Math.max((null!=d?d:0)-(null!=l?l:0),0);let f=null;if(!m.length&&_>.05){const t=Math.max(o,Math.min(h,n)-_*fe);f={start:t,end:Math.min(t+_*fe,n)}}const b=(t,e)=>K`<rect class=${e} x=${10*r(t.start)} y="0" width=${Math.max(10*(r(t.end)-r(t.start)),1.5)} height="30" rx="2" />`,v=m.some(t=>!t.grid),w=m.some(t=>t.grid);return Z`<div class="panel timeline">
      <div class="row-head">
        <span class="label">${Vt(e,"filtration")}</span>
        <span class="hours">
          <b>${Vt(e,"hours_of",{done:Gt(e,l,1),target:Gt(e,d,1)})}</b>
          ${null!==p?Z`<span class="muted"> · ${Vt(e,"hours_max",{max:Gt(e,p,1)})}</span>`:Q}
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
          ${m.map(t=>b(t,t.grid?"slot grid":"slot solar"))}
          ${f?b(f,"slot pending"):Q}
          ${g.map(t=>b(t,"slot done"))}
        </svg>
        ${h>=s&&h<=n?Z`<div class="mark deadline" style="left:${r(h)}%" title=${Vt(e,"deadline")}>
              <span></span>
            </div>`:Q}
        <div class="mark now" style="left:${r(o)}%"><span></span></div>
      </div>
      <div class="ticks">
        ${[0,6,12,18,24].map(t=>{const e=(Math.round(a)+t)%24;return Z`<span style="left:${t/24*100}%">${String(e).padStart(2,"0")}</span>`})}
      </div>
      <div class="legend">
        <span><i class="key done"></i>${Vt(e,"done")}</span>
        ${v?Z`<span><i class="key solar"></i>${Vt(e,"solar")}</span>`:Q}
        ${w?Z`<span><i class="key grid"></i>${Vt(e,"grid")}</span>`:Q}
        ${f?Z`<span><i class="key pending"></i>${Vt(e,"pending")}</span>`:Q}
        <span><i class="key deadline"></i>${Vt(e,"deadline")}
          ${new Date(h).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"})}</span>
      </div>
      ${this._renderWhy()}
    </div>`}_renderWhy(){var t,e,i;const o=this._lang,a=null!==(e=null===(t=this.entity("guaranteed_hours"))||void 0===t?void 0:t.attributes)&&void 0!==e?e:{};if("manual"===a.mode){const t=Number(a.forced_hours),e=Number.isFinite(t)?t:null!==(i=this.value("guaranteed_hours"))&&void 0!==i?i:0,s=Gt(o,e,Number.isInteger(e)?0:1),n="string"==typeof a.forced_until?Date.parse(a.forced_until):NaN,r=Number.isFinite(n)?Vt(o,"manual_until",{hours:s,date:new Date(n).toLocaleString(o,{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})}):Vt(o,"manual_until_changed",{hours:s});return Z`<div class="why forced">
        <span class="manual-chip">${Vt(o,"manual_mode")}</span><span>${r}</span>
      </div>`}const s="string"==typeof a.summary?a.summary:"";return s?Z`<div class="why"><span>${s}</span></div>`:Q}_renderBottles(){const t=$e.filter(t=>this._hasBottle(t));return t.length?Z`<div class="bottles ${1===t.length?"single":""}">
      ${t.map(t=>this._renderBottle(t))}
    </div>`:Q}_renderBottle(t){var e,i;const o=this._lang,a=this.value(`${t}_remaining_percent`),s=this.value(`${t}_remaining`),n=this.value(`${t}_days_remaining`),r=!0===this.on(`${t}_bottle_low`),l=null!==a&&a<=0,d=Math.min(Math.max(null!=a?a:0,0),100)/100*40+4,p=this.value(`${t}_dosed_today`),c=null!==(i=null===(e=this.entity(`${t}_remaining`))||void 0===e?void 0:e.attributes)&&void 0!==i?i:{},h="number"==typeof c.remaining_kg&&Number.isFinite(c.remaining_kg)?c.remaining_kg:null,u=Number(c.unconfirmed_ml);return Z`<div class="panel bottle ${t} ${r?"low":""}">
      <svg viewBox="0 0 34 56" aria-hidden="true">
        <defs>
          <clipPath id="pw-bottle-${t}">
            <path d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
          </clipPath>
        </defs>
        <g clip-path="url(#pw-bottle-${t})">
          <rect class="bottle-bg" x="0" y="0" width="34" height="56" />
          <rect class="bottle-fill" x="0" y="12" width="34" height="44" style="transform:scaleY(${(d/44).toFixed(4)})" />
        </g>
        <path class="bottle-outline" d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
      </svg>
      <div class="bottle-text">
        <span class="label">${Vt(o,t)}</span>
        <span class="bottle-level">
          ${Gt(o,a,0)}<small> %</small>
          ${r?Z`<span class="chip ${l?"bad":"warn"} tiny">${Vt(o,l?"empty":"low")}</span>`:Q}
        </span>
        <span class="muted small">
          ${null!==s?Z`${Gt(o,s/1e3,1)} L`:"—"}
          ${null!==h?Z` · ${Gt(o,h,1)} kg`:Q}
          ${null!==n?Z` · <span class="nowrap">${Vt(o,"days_left",{days:Gt(o,n,0)})}</span>`:Q}
        </span>
        ${null!==p&&p>0?Z`<span class="muted small">+${Gt(o,p,0)} mL</span>`:Q}
        ${Number.isFinite(u)&&u>0?Z`<span class="unconfirmed bad-text small">
              ${this._alarmIcon()}${Vt(o,"bottle_unconfirmed",{amount:this._amount(u)})}
            </span>`:Q}
      </div>
    </div>`}_renderProbes(){var t,e;const i=this._lang,o=["ph","orp"].filter(t=>this.eid(`${t}_confidence`)||this.eid(`${t}_calibration_due`)),a=null!==(e=null===(t=this.entity("model_confidence"))||void 0===t?void 0:t.state)&&void 0!==e?e:null,s="high"===a?"confidence_high":"medium"===a?"confidence_medium":"low"===a?"confidence_low":"learning"===a?"model_learning":null;return o.length||null!==s?Z`<div class="panel probes">
      ${o.map(t=>{var e;const o=null===(e=this.entity(`${t}_confidence`))||void 0===e?void 0:e.state,a=this.value(`${t}_calibration_due`),s=this.value(`${t}_probe_life`),n="high"===o?"confidence_high":"medium"===o?"confidence_medium":"low"===o?"confidence_low":null;return Z`<div class="probe">
          <span class="chip ${"high"===o?"ok":"medium"===o?"warn":"low"===o?"bad":""}"><span class="dot"></span>${Vt(i,"ph"===t?"probe_ph":"probe_orp")}</span>
          <span class="probe-text">
            ${n?Vt(i,n):"—"}
            ${null!==a?Z`<span class="muted">
                  ·
                  ${a>=0?Vt(i,"recalibrate_in",{days:Gt(i,a,0)}):Z`<span class="warn-text">${Vt(i,"recalibrate_overdue",{days:Gt(i,-a,0)})}</span>`}
                </span>`:Q}
            ${null!==s?Z`<span class="muted"> · ${Vt(i,"life_left",{percent:Gt(i,s,0)})}</span>`:Q}
            ${this._healthText(t)}
          </span>
        </div>`})}
      ${null!==s?Z`<div class="probe">
            <span class="chip accent"><span class="dot"></span>${Vt(i,"model")}</span>
            <span class="probe-text">${Vt(i,s)}</span>
          </div>`:Q}
    </div>`:Q}_healthText(t){const e=this.entity(`${t}_health`);if(!e)return Q;const i=this._lang;if(e.attributes.validating)return Z`<span class="muted"> · ${Vt(i,"validating")}</span>`;const o=e.state;return"good"===o||"fair"===o?Z`<span class="muted"> · ${Vt(i,"good"===o?"health_good":"health_fair")}</span>`:"worn"===o?Z`<span class="warn-text"> · ${Vt(i,"health_worn")}</span>`:Q}_renderTasks(){var t,e;const i=this._lang,o=this.entity("calibration_assistant"),a=o&&["prepare","settling","slow","rinse"].includes(o.state),s=Array.isArray(null===(t=this.entity("open_tasks"))||void 0===t?void 0:t.attributes.tasks)?this.entity("open_tasks").attributes.tasks:[];if(!a&&!s.length)return Q;const n=this.eid("tasks"),r=null==o?void 0:o.attributes.reading;return Z`<div class="panel probes tasks">
      ${a?Z`<div class="probe care-row">
            <span class="chip accent"><span class="dot"></span>${Vt(i,"calib_title")}</span>
            <span class="probe-text">
              ${null!==(e=o.attributes.instructions)&&void 0!==e?e:""}
              ${"number"==typeof r?Z`<span class="muted"> · ${Vt(i,"calib_reading",{value:Gt(i,r,"ph"===o.attributes.probe?2:0)})}</span>`:Q}
              <span class="task-actions">
                ${"settling"!==o.state?Z`<button class="task-button" @click=${()=>this._press("calibration_next")}>
                      ${Vt(i,"calib_next")}
                    </button>`:Q}
                <button class="task-button" @click=${()=>this._press("calibration_cancel")}>
                  ${Vt(i,"calib_cancel")}
                </button>
              </span>
            </span>
          </div>`:Q}
      ${s.length?Z`<div class="tasks-title">${Vt(i,"tasks_title")}</div>
            ${s.map(t=>Z`<div class="probe care-row">
                <span class="chip warn"><span class="dot"></span>${t.title}</span>
                <span class="probe-text">
                  <span class="task-description">${t.description}</span>
                  ${n?Z`<span class="task-actions">
                        <button class="task-button" @click=${()=>this._taskDone(n,t.uid)}>
                          ${Vt(i,"task_done")}
                        </button>
                      </span>`:Q}
                </span>
              </div>`)}`:Q}
    </div>`}_press(t){const e=this.eid(t);this.hass&&e&&Promise.resolve(this.hass.callService("button","press",{entity_id:e})).catch(()=>{})}_taskDone(t,e){this.hass&&Promise.resolve(this.hass.callService("todo","update_item",{entity_id:t,item:e,status:"completed"})).catch(()=>{})}_clock(t){const e=new Date(String(t));if(Number.isNaN(e.getTime()))return"—";const i=t=>String(t).padStart(2,"0");return`${i(e.getHours())}:${i(e.getMinutes())}`}_renderCare(){var t,e,i,o,a,s,n,r;const l=this._lang,d=[],p=(t,e,i,o=Q)=>d.push(Z`<div class="probe care-row">
        <span class="chip ${t}"><span class="dot"></span>${e}</span>
        <span class="probe-text">${i}${o}</span>
      </div>`),c=this.entity("safe_to_swim");if(c&&("on"===c.state||"off"===c.state)){const t="on"===c.state;p(t?"ok":"bad",Vt(l,t?"swim_ok":"swim_no"),t?"":(h="swim",u=c.attributes.reasons,(Array.isArray(u)?u:[]).map(t=>Bt(l,h,t)).join(", ")))}var h,u;const g=this.entity("safety_stop");if("on"===(null==g?void 0:g.state)){const t=g.attributes.reason;p("bad",Vt(l,"safety_stop"),"no_flow"===t?Vt(l,"safety_no_flow"):Bt(l,"filter",t))}const m=this.entity("coordination");if(m&&"independent"!==m.state&&"unavailable"!==m.state){const t=m.attributes,e=[Bt(l,"coordination",m.state)],i=t.active_request;i&&e.push(Vt(l,"hold"===i.kind?"coord_hold":"coord_run",{time:this._clock(i.until),what:Bt(l,"request",i.reason)})),"cooperative"===m.state&&t.unmanaged_reason&&e.push(Vt(l,"coord_unmanaged",{reason:Bt(l,"refusal",t.unmanaged_reason)}));const o=t.last_result;o&&e.push(Vt(l,"coord_refused",{what:Bt(l,"request",o.what),reason:Bt(l,"refusal",o.reason||"rejected")}));p("degraded"===m.state||o?"warn":"cooperative"===m.state?"ok":"accent",Vt(l,"solarsplit"),e.join(" · "))}for(const a of $e){const s=null===(t=this.entity(`${a}_status`))||void 0===t?void 0:t.state;if("scale_unconfirmed"===s){p("bad",Vt(l,a),Vt(l,"scale_unconfirmed"));continue}const n=null===(i=null===(e=this.entity(`${a}_dose`))||void 0===e?void 0:e.attributes)||void 0===i?void 0:i.refusal;!n||"hold_rejected"!==s&&"stop_soon"!==s||p("warn",Vt(l,a),`${null!==(o=this.stateText(`${a}_status`))&&void 0!==o?o:s}: ${Bt(l,"refusal",n.reason||"rejected")}`)}for(const t of["ph","orp"]){const e=this.entity(`${t}_probe_decalibrated`);if("on"!==(null==e?void 0:e.state))continue;const i=!0===e.attributes.acknowledged;p(i?"warn":"bad",Vt(l,"ph"===t?"probe_ph":"probe_orp"),Vt(l,i?"probe_acknowledged":"probe_decalibrated"))}"on"===(null===(a=this.entity("frost_protection"))||void 0===a?void 0:a.state)&&p("accent",Vt(l,"frost"),Vt(l,"frost_on"));const _=this.entity("shock");_&&["pending","dosing","active"].includes(_.state)&&p("accent",Vt(l,"shock"),Bt(l,"shock",_.state));const f=this.entity("langelier_index"),b=this.value("langelier_index");if(f&&null!==b){const t=String(f.attributes.state||"unknown"),e=b>0?"+":b<0?"−":"";p("balanced"===t?"ok":t.startsWith("slightly")?"warn":"bad",Vt(l,"balance"),`${Vt(l,"lsi",{value:e+Gt(l,Math.abs(b),2)})} · ${Bt(l,"balance",t)}`,f.attributes.advice?Z`<span class="muted"> · ${f.attributes.advice}</span>`:Q)}const v=this.entity("min_free_chlorine");!0===(null==v?void 0:v.attributes.high)&&p("warn","CYA",Vt(l,"cya_high",{cya:Gt(l,Number(v.attributes.cyanuric_acid),0),min:Gt(l,this.value("min_free_chlorine"),1)}));const w=this.entity("filter_state");if(w&&"unavailable"!==w.state&&"unknown"!==w.state){const t="ok"===w.state?"ok":"learning"===w.state?"accent":"getting_dirty"===w.state?"warn":"bad",e=[Bt(l,"filter",w.state)],i=this.value("filter_hours");null!==i&&e.push(Vt(l,"filter_since",{hours:Gt(l,i,0)}));const o=this.value("pump_power_deviation");null!==o&&e.push(Vt(l,"filter_deviation",{percent:(o>0?"+":o<0?"−":"")+Gt(l,Math.abs(o),0)})),p(t,Vt(l,"filter"),e.join(" · "))}const $=this.entity("tablets"),x=this.value("tablets");$&&null!==x&&x>0&&p("accent",Vt(l,"tablets"),Vt(l,"tablets_left",{count:Gt(l,x,x%1?1:0),days:Gt(l,Number($.attributes.days_left),1)}));const y=this.entity("manual_suggestion"),k=null===(s=null==y?void 0:y.attributes)||void 0===s?void 0:s.steps,S=Number(null===(n=null==y?void 0:y.attributes)||void 0===n?void 0:n.amount);let A=Q;if(y&&Array.isArray(k)&&k.length&&Number.isFinite(S)&&S>0){const t=["liquid","granular","acid","acid_then_chlorine"].includes(y.state)?y.state:"liquid";A=Z`<div class="byhand">
        <div class="byhand-head">
          <span class="chip warn"><span class="dot"></span>${Vt(l,"by_hand")}</span>
          <b class="byhand-amount">${Gt(l,S,0)} ${"g"===y.attributes.unit?"g":"mL"}</b>
          <span class="byhand-what">${Vt(l,`byhand_${t}`)}</span>
        </div>
        <ol class="byhand-steps">
          ${k.map(t=>Z`<li>${String(t)}</li>`)}
        </ol>
      </div>`}else if("measure"===(null==y?void 0:y.state)&&Array.isArray(k)&&k.length)A=Z`<div class="byhand">
        <div class="byhand-head">
          <span class="chip warn"><span class="dot"></span>${Vt(l,"by_hand")}</span>
          <b class="byhand-amount">${Vt(l,"byhand_measure")}</b>
        </div>
        <ol class="byhand-steps">
          ${k.map(t=>Z`<li>${String(t)}</li>`)}
        </ol>
      </div>`;else{const t=null===(r=null==y?void 0:y.attributes)||void 0===r?void 0:r.suggestions;for(const e of Array.isArray(t)?t:[])(null==e?void 0:e.text)&&p("warn",Vt(l,"by_hand"),String(e.text))}return d.length||A!==Q?Z`<div class="panel probes care">${d}${A}</div>`:Q}_renderExplanation(){const t=this.entity("explanation");if(!t)return Q;const e=String(t.attributes.text||t.state);return Z`<div class="explanation">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3a9 9 0 0 0-7.800 13.500L3 21l4.700-1.200A9 9 0 1 0 12 3zm-1 5h2v2h-2zm0 4h2v5h-2z" />
      </svg>
      <p>${e}</p>
    </div>`}}He.properties={...Zt.properties,_history:{state:!0},_visible:{state:!0},_detail:{state:!0},_logging:{state:!0},_logValue:{state:!0},_logError:{state:!0},_pump:{state:!0},_pumpError:{state:!0}},He.styles=[te,h`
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
      /* Light effects: one wave layer moves, slowly and a few steps a second,
         so that most frames have nothing new to paint; the rest stands still. */
      :host([effects="light"]) .wave,
      :host([effects="light"]) .caustics,
      :host([effects="off"]) .wave,
      :host([effects="off"]) .caustics,
      :host([effects="off"]) .running .streak,
      :host([effects="off"]) .fan.spin {
        animation-name: none;
        will-change: auto;
      }
      :host([effects="light"]) .wave.w2 {
        animation-name: pw-drift;
        animation-duration: calc(var(--pw-wave) * 6);
        animation-timing-function: steps(120);
      }
      :host([effects="light"]) .running .streak {
        animation-timing-function: steps(5);
      }
      :host([effects="light"]) .fan.spin {
        animation-timing-function: steps(8);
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
      /* Longhands on purpose, here and for the drops: the shorthand would
         reset the delay of each bubble, set by a less specific rule below,
         and they would all rise together in one clump. */
      .dosing.flow .bubble {
        animation-name: pw-rise;
        animation-duration: 2.600s;
        animation-timing-function: ease-in;
        animation-iteration-count: infinite;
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
      /* Slow frames, first step: four bubbles instead of seven, rising at
         two thirds of the speed. */
      .anim-reduced .dosing.flow .bubble {
        animation-duration: 3.900s;
      }
      .anim-reduced .dosing.flow .b1 {
        animation-delay: 0.975s;
      }
      .anim-reduced .dosing.flow .b2 {
        animation-delay: 1.950s;
      }
      .anim-reduced .dosing.flow .b3 {
        animation-delay: 2.925s;
      }
      .anim-reduced .dosing.flow .b4,
      .anim-reduced .dosing.flow .b5,
      .anim-reduced .dosing.flow .b6 {
        animation-name: none;
      }
      /* Still bubbles (reduced motion, frames that stay slow): drawn, not
         animated. */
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
        animation-name: pw-drop;
        animation-duration: 1.500s;
        animation-timing-function: linear;
        animation-iteration-count: infinite;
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
      button.pump-chip {
        font: inherit;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;
      }
      button.pump-chip:focus-visible,
      .dialog-button:focus-visible {
        outline: 2px solid #fff;
        outline-offset: 2px;
      }
      /* The dialog of the pump pill, over the whole pool. */
      .pump-dialog {
        position: absolute;
        top: 8px;
        right: 8px;
        bottom: 8px;
        left: 8px;
        z-index: 1;
        display: flex;
        flex-direction: column;
        gap: 8px;
        box-sizing: border-box;
        padding: 10px 12px;
        border-radius: 12px;
        font-size: 12.500px;
        line-height: 1.350;
        color: #fff;
        background: rgba(4, 20, 36, 0.96);
        border: 1px solid rgba(255, 255, 255, 0.18);
      }
      .dialog-body {
        flex: 1 1 auto;
        min-height: 0;
        overflow-y: auto;
      }
      .dialog-body b {
        display: block;
        font-size: 14px;
        font-weight: 650;
      }
      .dialog-body p {
        margin: 4px 0 0;
      }
      .dialog-body .note {
        opacity: 0.75;
        font-size: 11.500px;
      }
      .dialog-body .failed {
        display: flex;
        align-items: center;
        gap: 5px;
        color: #fecdd3;
      }
      .dialog-actions {
        display: flex;
        justify-content: flex-end;
        gap: 8px;
        flex: none;
      }
      .dialog-button {
        font: inherit;
        font-size: 12.500px;
        font-weight: 650;
        padding: 6px 14px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.28);
        background: rgba(255, 255, 255, 0.08);
        color: #fff;
        cursor: pointer;
      }
      .dialog-button.confirm {
        background: linear-gradient(135deg, rgba(40, 150, 190, 0.85), rgba(40, 96, 200, 0.85));
      }
      .pump-dialog.cancel .dialog-button.confirm {
        background: linear-gradient(135deg, rgba(214, 150, 20, 0.9), rgba(214, 96, 20, 0.9));
      }
      .chip.dose.acid {
        color: var(--pw-acid-bright);
      }
      .chip.dose.chlorine {
        color: var(--pw-chlorine-bright);
      }
      .pool-actions .chip.last,
      .pool-actions .chip.mixing {
        color: rgba(234, 247, 255, 0.78);
      }
      .chip.mixing .swatch {
        display: inline-block;
        margin-right: 6px;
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
      /* The sentence about the dose that is mixing is read whole. */
      .gauge-status .wrap {
        min-width: 0;
        line-height: 1.300;
      }
      .gauge-status .swatch {
        flex: none;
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
      .why {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 4px 8px;
        margin-top: 8px;
        font-size: 12.500px;
        line-height: 1.35;
        color: var(--pw-muted);
      }
      .why.forced {
        color: var(--primary-text-color);
      }
      .byhand {
        margin-top: 8px;
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
      }
      .byhand:first-child {
        margin-top: 0;
        padding-top: 0;
        border-top: 0;
      }
      .byhand-head {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px 10px;
      }
      .byhand-amount {
        font-size: 22px;
        font-weight: 700;
        line-height: 1.1;
        color: var(--primary-text-color);
        white-space: nowrap;
      }
      .byhand-what {
        font-size: 13px;
        color: var(--primary-text-color);
      }
      .byhand-steps {
        margin: 6px 0 0;
        padding-left: 20px;
        font-size: 12.500px;
        line-height: 1.4;
        color: var(--pw-muted);
      }
      .byhand-steps li + li {
        margin-top: 3px;
      }
      .manual-chip {
        padding: 1px 8px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: var(--pw-warn);
        border: 1px solid currentColor;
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
      .nowrap {
        white-space: nowrap;
      }
      /* Doses counted that had no effect on the water: said quietly. */
      .unconfirmed {
        display: flex;
        align-items: center;
        gap: 4px;
      }
      .unconfirmed .alarm-icon {
        width: 12px;
        height: 12px;
        animation: none;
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

      /* Tasks for the user */
      .tasks-title {
        font-size: 12px;
        font-weight: 600;
        color: var(--pw-muted);
      }
      .task-description {
        display: block;
        white-space: pre-line;
      }
      .task-actions {
        display: flex;
        gap: 8px;
        margin-top: 6px;
      }
      .task-button {
        font: inherit;
        font-size: 12px;
        padding: 4px 12px;
        border-radius: 999px;
        border: 1px solid var(--pw-accent-25);
        background: var(--pw-accent-12);
        color: var(--pw-text);
        cursor: pointer;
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
      ${Kt("(min-width: 620px)","pw-wide",[[".pool","grid-column:1;height:auto;min-height:230px"],[".gauges","grid-column:2"],[".bottles","grid-column:1"],[".probes","grid-column:2"],[".big","font-size:54px"]])}
      ${Kt("(max-width: 380px)","pw-narrow",[["ha-card","padding:12px"],[".bottles","grid-template-columns:1fr"],[".big","font-size:38px"],[".pool","height:170px"],[".reading","font-size:23px"],[".boost span small","display:none"]])}
      /* Without the blur behind them, the chips over the water need more body. */
      ${function(t){const e=t.map(([t,e])=>`${t}{${e}}`).join(""),i=t.map(([t,e])=>`${(t=>t.split(",").map(t=>`:host([effects="light"]) ${t.trim()},:host([effects="off"]) ${t.trim()}`).join(","))(t)}{${e};-webkit-backdrop-filter:none;backdrop-filter:none}`).join("");return c(`@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))){${e}}${i}`)}([[".pool-actions .chip","background:rgba(4,20,36,0.78)"],[".pool-actions .chip.bad","background:rgba(110,14,32,0.82)"],[".boost","background:linear-gradient(135deg,rgba(40,150,190,0.85),rgba(40,96,200,0.85))"],[".boost.active","background:linear-gradient(135deg,rgba(214,150,20,0.9),rgba(214,96,20,0.9))"]])}
      ${Jt([[".water-temp > * + *","left",4],[".pool-actions > * + *:not(.boost)","left",8],[".boost > * + *","left",8],[".gauge > * + *","top",4],[".trend svg","right",3],[".gauge-status > * + *","left",6],[".legend > span","right",14],[".legend span > i","right",5],[".bottle > * + *","left",12],[".bottle-level > .chip","left",6],[".probes > * + *","top",8],[".probe > * + *","left",10],[".explanation > * + *","left",10],[".gauge-name > * + *","left",5],[".manual > * + *","top",6],[".log > * + *","left",6],[".log label > * + *","left",6],[".small-button > svg","right",4],[".dose-detail > * + *","left",10],[".pump-dialog > * + *","top",8],[".dialog-actions > * + *","left",8],[".dialog-body .failed > * + *","left",5],[".unconfirmed > * + *","left",4]])}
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
    `];const Le=[["poolwise-card",He],["poolwise-chart-card",le],["poolwise-card-editor",class extends me{constructor(){super(...arguments),this.sections=de,this.withRange=!1,this.withDosing=!0}}],["poolwise-chart-card-editor",class extends me{constructor(){super(...arguments),this.sections=he,this.withRange=!0}}]];for(const[t,e]of Le)customElements.get(t)||customElements.define(t,e);const De=window;De.customCards=De.customCards||[];const Te=(document.documentElement.lang||navigator.language||"").toLowerCase().startsWith("es"),Ne=[{type:"poolwise-card",name:"PoolWise",description:Te?"La piscina de un vistazo: agua, pH, ORP, plan de filtrado, garrafas y sondas.":"The pool at a glance: water, pH, ORP, filtration plan, bottles and probes.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"},{type:"poolwise-chart-card",name:Te?"Gráficas de PoolWise":"PoolWise charts",description:Te?"pH, ORP, temperatura, producto dosificado y horas de filtrado a lo largo del tiempo.":"pH, ORP, temperature, product dosed and filtration hours over time.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"}];for(const t of Ne)De.customCards.some(e=>e.type===t.type)||De.customCards.push(t);
