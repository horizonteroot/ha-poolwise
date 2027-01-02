var t,e,i,a,o,s;const n=globalThis,r=n.ShadowRoot&&(void 0===n.ShadyCSS||n.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,l=Symbol(),d=new WeakMap;let h=class{constructor(t,e,i){if(this._$cssResult$=!0,i!==l)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o;const e=this.t;if(r&&void 0===t){const i=void 0!==e&&1===e.length;i&&(t=d.get(e)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),i&&d.set(e,t))}return t}toString(){return this.cssText}};const c=t=>new h("string"==typeof t?t:t+"",void 0,l),p=(t,...e)=>{const i=1===t.length?t[0]:e.reduce((e,i,a)=>e+(t=>{if(!0===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+t[a+1],t[0]);return new h(i,t,l)},u=r?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const i of t.cssRules)e+=i.cssText;return c(e)})(t):t,{is:_,defineProperty:m,getOwnPropertyDescriptor:g,getOwnPropertyNames:f,getOwnPropertySymbols:b,getPrototypeOf:v}=Object,w=globalThis,y=w.trustedTypes,x=y?y.emptyScript:"",k=w.reactiveElementPolyfillSupport,$=(t,e)=>t,A={toAttribute(t,e){switch(e){case Boolean:t=t?x:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t)}return t},fromAttribute(t,e){let i=t;switch(e){case Boolean:i=null!==t;break;case Number:i=null===t?null:Number(t);break;case Object:case Array:try{i=JSON.parse(t)}catch(t){i=null}}return i}},M=(t,e)=>!_(t,e),S={attribute:!0,type:String,converter:A,reflect:!1,useDefault:!1,hasChanged:M};null!==(t=Symbol.metadata)&&void 0!==t||(Symbol.metadata=Symbol("metadata")),null!==(e=w.litPropertyMetadata)&&void 0!==e||(w.litPropertyMetadata=new WeakMap);let z=class extends HTMLElement{static addInitializer(t){var e;this._$Ei(),(null!==(e=this.l)&&void 0!==e?e:this.l=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=S){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){const i=Symbol(),a=this.getPropertyDescriptor(t,i,e);void 0!==a&&m(this.prototype,t,a)}}static getPropertyDescriptor(t,e,i){var a;const{get:o,set:s}=null!==(a=g(this.prototype,t))&&void 0!==a?a:{get(){return this[e]},set(t){this[e]=t}};return{get:o,set(e){const a=null==o?void 0:o.call(this);null==s||s.call(this,e),this.requestUpdate(t,a,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){var e;return null!==(e=this.elementProperties.get(t))&&void 0!==e?e:S}static _$Ei(){if(this.hasOwnProperty($("elementProperties")))return;const t=v(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty($("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty($("properties"))){const t=this.properties,e=[...f(t),...b(t)];for(const i of e)this.createProperty(i,t[i])}const t=this[Symbol.metadata];if(null!==t){const e=litPropertyMetadata.get(t);if(void 0!==e)for(const[t,i]of e)this.elementProperties.set(t,i)}this._$Eh=new Map;for(const[t,e]of this.elementProperties){const i=this._$Eu(t,e);void 0!==i&&this._$Eh.set(i,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const e=[];if(Array.isArray(t)){const i=new Set(t.flat(1/0).reverse());for(const t of i)e.unshift(u(t))}else void 0!==t&&e.push(u(t));return e}static _$Eu(t,e){const i=e.attribute;return!1===i?void 0:"string"==typeof i?i:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){var t;this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),null===(t=this.constructor.l)||void 0===t||t.forEach(t=>t(this))}addController(t){var e,i;(null!==(e=this._$EO)&&void 0!==e?e:this._$EO=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&(null===(i=t.hostConnected)||void 0===i||i.call(t))}removeController(t){var e;null===(e=this._$EO)||void 0===e||e.delete(t)}_$E_(){const t=new Map,e=this.constructor.elementProperties;for(const i of e.keys())this.hasOwnProperty(i)&&(t.set(i,this[i]),delete this[i]);t.size>0&&(this._$Ep=t)}createRenderRoot(){var t;const e=null!==(t=this.shadowRoot)&&void 0!==t?t:this.attachShadow(this.constructor.shadowRootOptions);return((t,e)=>{if(r)t.adoptedStyleSheets=e.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const i of e){const e=document.createElement("style"),a=n.litNonce;void 0!==a&&e.setAttribute("nonce",a),e.textContent=i.cssText,t.appendChild(e)}})(e,this.constructor.elementStyles),e}connectedCallback(){var t,e;null!==(t=this.renderRoot)&&void 0!==t||(this.renderRoot=this.createRenderRoot()),this.enableUpdating(!0),null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostConnected)||void 0===e?void 0:e.call(t)})}enableUpdating(t){}disconnectedCallback(){var t;null===(t=this._$EO)||void 0===t||t.forEach(t=>{var e;return null===(e=t.hostDisconnected)||void 0===e?void 0:e.call(t)})}attributeChangedCallback(t,e,i){this._$AK(t,i)}_$ET(t,e){var i;const a=this.constructor.elementProperties.get(t),o=this.constructor._$Eu(t,a);if(void 0!==o&&!0===a.reflect){const s=(void 0!==(null===(i=a.converter)||void 0===i?void 0:i.toAttribute)?a.converter:A).toAttribute(e,a.type);this._$Em=t,null==s?this.removeAttribute(o):this.setAttribute(o,s),this._$Em=null}}_$AK(t,e){var i,a,o;const s=this.constructor,n=s._$Eh.get(t);if(void 0!==n&&this._$Em!==n){const t=s.getPropertyOptions(n),r="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==(null===(i=t.converter)||void 0===i?void 0:i.fromAttribute)?t.converter:A;this._$Em=n;const l=r.fromAttribute(e,t.type);this[n]=null!==(o=null!=l?l:null===(a=this._$Ej)||void 0===a?void 0:a.get(n))&&void 0!==o?o:l,this._$Em=null}}requestUpdate(t,e,i,a=!1,o){var s,n;if(void 0!==t){const r=this.constructor;if(!1===a&&(o=this[t]),null!=i||(i=r.getPropertyOptions(t)),!((null!==(s=i.hasChanged)&&void 0!==s?s:M)(o,e)||i.useDefault&&i.reflect&&o===(null===(n=this._$Ej)||void 0===n?void 0:n.get(t))&&!this.hasAttribute(r._$Eu(t,i))))return;this.C(t,e,i)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(t,e,{useDefault:i,reflect:a,wrapped:o},s){var n,r,l;i&&!(null!==(n=this._$Ej)&&void 0!==n?n:this._$Ej=new Map).has(t)&&(this._$Ej.set(t,null!==(r=null!=s?s:e)&&void 0!==r?r:this[t]),!0!==o||void 0!==s)||(this._$AL.has(t)||(this.hasUpdated||i||(e=void 0),this._$AL.set(t,e)),!0===a&&this._$Em!==t&&(null!==(l=this._$Eq)&&void 0!==l?l:this._$Eq=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){var t,e;if(!this.isUpdatePending)return;if(!this.hasUpdated){if(null!==(t=this.renderRoot)&&void 0!==t||(this.renderRoot=this.createRenderRoot()),this._$Ep){for(const[t,e]of this._$Ep)this[t]=e;this._$Ep=void 0}const e=this.constructor.elementProperties;if(e.size>0)for(const[t,i]of e){const{wrapped:e}=i,a=this[t];!0!==e||this._$AL.has(t)||void 0===a||this.C(t,void 0,i,a)}}let i=!1;const a=this._$AL;try{i=this.shouldUpdate(a),i?(this.willUpdate(a),null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostUpdate)||void 0===e?void 0:e.call(t)}),this.update(a)):this._$EM()}catch(a){throw i=!1,this._$EM(),a}i&&this._$AE(a)}willUpdate(t){}_$AE(t){var e;null===(e=this._$EO)||void 0===e||e.forEach(t=>{var e;return null===(e=t.hostUpdated)||void 0===e?void 0:e.call(t)}),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&(this._$Eq=this._$Eq.forEach(t=>this._$ET(t,this[t]))),this._$EM()}updated(t){}firstUpdated(t){}};z.elementStyles=[],z.shadowRootOptions={mode:"open"},z[$("elementProperties")]=new Map,z[$("finalized")]=new Map,null==k||k({ReactiveElement:z}),(null!==(i=w.reactiveElementVersions)&&void 0!==i?i:w.reactiveElementVersions=[]).push("2.1.2");const P=globalThis,E=t=>t,C=P.trustedTypes,N=C?C.createPolicy("lit-html",{createHTML:t=>t}):void 0,L="$lit$",T=`lit$${Math.random().toFixed(9).slice(2)}$`,j="?"+T,F=`<${j}>`,D=document,H=()=>D.createComment(""),q=t=>null===t||"object"!=typeof t&&"function"!=typeof t,R=Array.isArray,O="[ \t\n\f\r]",B=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,U=/-->/g,W=/>/g,I=RegExp(`>|${O}(?:([^\\s"'>=/]+)(${O}*=${O}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),V=/'/g,G=/"/g,K=/^(?:script|style|textarea|title)$/i,X=t=>(e,...i)=>({_$litType$:t,strings:e,values:i}),Y=X(1),Q=X(2),Z=Symbol.for("lit-noChange"),J=Symbol.for("lit-nothing"),tt=new WeakMap,et=D.createTreeWalker(D,129);function it(t,e){if(!R(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==N?N.createHTML(e):e}const at=(t,e)=>{const i=t.length-1,a=[];let o,s=2===e?"<svg>":3===e?"<math>":"",n=B;for(let e=0;e<i;e++){const i=t[e];let r,l,d=-1,h=0;for(;h<i.length&&(n.lastIndex=h,l=n.exec(i),null!==l);)h=n.lastIndex,n===B?"!--"===l[1]?n=U:void 0!==l[1]?n=W:void 0!==l[2]?(K.test(l[2])&&(o=RegExp("</"+l[2],"g")),n=I):void 0!==l[3]&&(n=I):n===I?">"===l[0]?(n=null!=o?o:B,d=-1):void 0===l[1]?d=-2:(d=n.lastIndex-l[2].length,r=l[1],n=void 0===l[3]?I:'"'===l[3]?G:V):n===G||n===V?n=I:n===U||n===W?n=B:(n=I,o=void 0);const c=n===I&&t[e+1].startsWith("/>")?" ":"";s+=n===B?i+F:d>=0?(a.push(r),i.slice(0,d)+L+i.slice(d)+T+c):i+T+(-2===d?e:c)}return[it(t,s+(t[i]||"<?>")+(2===e?"</svg>":3===e?"</math>":"")),a]};class ot{constructor({strings:t,_$litType$:e},i){let a;this.parts=[];let o=0,s=0;const n=t.length-1,r=this.parts,[l,d]=at(t,e);if(this.el=ot.createElement(l,i),et.currentNode=this.el.content,2===e||3===e){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes)}for(;null!==(a=et.nextNode())&&r.length<n;){if(1===a.nodeType){if(a.hasAttributes())for(const t of a.getAttributeNames())if(t.endsWith(L)){const e=d[s++],i=a.getAttribute(t).split(T),n=/([.?@])?(.*)/.exec(e);r.push({type:1,index:o,name:n[2],strings:i,ctor:"."===n[1]?dt:"?"===n[1]?ht:"@"===n[1]?ct:lt}),a.removeAttribute(t)}else t.startsWith(T)&&(r.push({type:6,index:o}),a.removeAttribute(t));if(K.test(a.tagName)){const t=a.textContent.split(T),e=t.length-1;if(e>0){a.textContent=C?C.emptyScript:"";for(let i=0;i<e;i++)a.append(t[i],H()),et.nextNode(),r.push({type:2,index:++o});a.append(t[e],H())}}}else if(8===a.nodeType)if(a.data===j)r.push({type:2,index:o});else{let t=-1;for(;-1!==(t=a.data.indexOf(T,t+1));)r.push({type:7,index:o}),t+=T.length-1}o++}}static createElement(t,e){const i=D.createElement("template");return i.innerHTML=t,i}}function st(t,e,i=t,a){var o,s,n;if(e===Z)return e;let r=void 0!==a?null===(o=i._$Co)||void 0===o?void 0:o[a]:i._$Cl;const l=q(e)?void 0:e._$litDirective$;return(null==r?void 0:r.constructor)!==l&&(null===(s=null==r?void 0:r._$AO)||void 0===s||s.call(r,!1),void 0===l?r=void 0:(r=new l(t),r._$AT(t,i,a)),void 0!==a?(null!==(n=i._$Co)&&void 0!==n?n:i._$Co=[])[a]=r:i._$Cl=r),void 0!==r&&(e=st(t,r._$AS(t,e.values),r,a)),e}class nt{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){var e;const{el:{content:i},parts:a}=this._$AD,o=(null!==(e=null==t?void 0:t.creationScope)&&void 0!==e?e:D).importNode(i,!0);et.currentNode=o;let s=et.nextNode(),n=0,r=0,l=a[0];for(;void 0!==l;){if(n===l.index){let e;2===l.type?e=new rt(s,s.nextSibling,this,t):1===l.type?e=new l.ctor(s,l.name,l.strings,this,t):6===l.type&&(e=new pt(s,this,t)),this._$AV.push(e),l=a[++r]}n!==(null==l?void 0:l.index)&&(s=et.nextNode(),n++)}return et.currentNode=D,o}p(t){let e=0;for(const i of this._$AV)void 0!==i&&(void 0!==i.strings?(i._$AI(t,i,e),e+=i.strings.length-2):i._$AI(t[e])),e++}}class rt{get _$AU(){var t,e;return null!==(e=null===(t=this._$AM)||void 0===t?void 0:t._$AU)&&void 0!==e?e:this._$Cv}constructor(t,e,i,a){var o;this.type=2,this._$AH=J,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=i,this.options=a,this._$Cv=null===(o=null==a?void 0:a.isConnected)||void 0===o||o}get parentNode(){let t=this._$AA.parentNode;const e=this._$AM;return void 0!==e&&11===(null==t?void 0:t.nodeType)&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=st(this,t,e),q(t)?t===J||null==t||""===t?(this._$AH!==J&&this._$AR(),this._$AH=J):t!==this._$AH&&t!==Z&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):(t=>R(t)||"function"==typeof(null==t?void 0:t[Symbol.iterator]))(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==J&&q(this._$AH)?this._$AA.nextSibling.data=t:this.T(D.createTextNode(t)),this._$AH=t}$(t){var e;const{values:i,_$litType$:a}=t,o="number"==typeof a?this._$AC(t):(void 0===a.el&&(a.el=ot.createElement(it(a.h,a.h[0]),this.options)),a);if((null===(e=this._$AH)||void 0===e?void 0:e._$AD)===o)this._$AH.p(i);else{const t=new nt(o,this),e=t.u(this.options);t.p(i),this.T(e),this._$AH=t}}_$AC(t){let e=tt.get(t.strings);return void 0===e&&tt.set(t.strings,e=new ot(t)),e}k(t){R(this._$AH)||(this._$AH=[],this._$AR());const e=this._$AH;let i,a=0;for(const o of t)a===e.length?e.push(i=new rt(this.O(H()),this.O(H()),this,this.options)):i=e[a],i._$AI(o),a++;a<e.length&&(this._$AR(i&&i._$AB.nextSibling,a),e.length=a)}_$AR(t=this._$AA.nextSibling,e){var i;for(null===(i=this._$AP)||void 0===i||i.call(this,!1,!0,e);t!==this._$AB;){const e=E(t).nextSibling;E(t).remove(),t=e}}setConnected(t){var e;void 0===this._$AM&&(this._$Cv=t,null===(e=this._$AP)||void 0===e||e.call(this,t))}}class lt{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,i,a,o){this.type=1,this._$AH=J,this._$AN=void 0,this.element=t,this.name=e,this._$AM=a,this.options=o,i.length>2||""!==i[0]||""!==i[1]?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=J}_$AI(t,e=this,i,a){const o=this.strings;let s=!1;if(void 0===o)t=st(this,t,e,0),s=!q(t)||t!==this._$AH&&t!==Z,s&&(this._$AH=t);else{const a=t;let n,r;for(t=o[0],n=0;n<o.length-1;n++)r=st(this,a[i+n],e,n),r===Z&&(r=this._$AH[n]),s||(s=!q(r)||r!==this._$AH[n]),r===J?t=J:t!==J&&(t+=(null!=r?r:"")+o[n+1]),this._$AH[n]=r}s&&!a&&this.j(t)}j(t){t===J?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,null!=t?t:"")}}class dt extends lt{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===J?void 0:t}}class ht extends lt{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==J)}}class ct extends lt{constructor(t,e,i,a,o){super(t,e,i,a,o),this.type=5}_$AI(t,e=this){var i;if((t=null!==(i=st(this,t,e,0))&&void 0!==i?i:J)===Z)return;const a=this._$AH,o=t===J&&a!==J||t.capture!==a.capture||t.once!==a.once||t.passive!==a.passive,s=t!==J&&(a===J||o);o&&this.element.removeEventListener(this.name,this,a),s&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){var e,i;"function"==typeof this._$AH?this._$AH.call(null!==(i=null===(e=this.options)||void 0===e?void 0:e.host)&&void 0!==i?i:this.element,t):this._$AH.handleEvent(t)}}class pt{constructor(t,e,i){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(t){st(this,t)}}const ut=P.litHtmlPolyfillSupport;null==ut||ut(ot,rt),(null!==(a=P.litHtmlVersions)&&void 0!==a?a:P.litHtmlVersions=[]).push("3.3.3");const _t=globalThis;class mt extends z{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){var t,e;const i=super.createRenderRoot();return null!==(t=(e=this.renderOptions).renderBefore)&&void 0!==t||(e.renderBefore=i.firstChild),i}update(t){const e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=((t,e,i)=>{var a,o;const s=null!==(a=null==i?void 0:i.renderBefore)&&void 0!==a?a:e;let n=s._$litPart$;if(void 0===n){const t=null!==(o=null==i?void 0:i.renderBefore)&&void 0!==o?o:null;s._$litPart$=n=new rt(e.insertBefore(H(),t),t,void 0,null!=i?i:{})}return n._$AI(t),n})(e,this.renderRoot,this.renderOptions)}connectedCallback(){var t;super.connectedCallback(),null===(t=this._$Do)||void 0===t||t.setConnected(!0)}disconnectedCallback(){var t;super.disconnectedCallback(),null===(t=this._$Do)||void 0===t||t.setConnected(!1)}render(){return Z}}mt._$litElement$=!0,mt.finalized=!0,null===(o=_t.litElementHydrateSupport)||void 0===o||o.call(_t,{LitElement:mt});const gt=_t.litElementPolyfillSupport;null==gt||gt({LitElement:mt}),(null!==(s=_t.litElementVersions)&&void 0!==s?s:_t.litElementVersions=[]).push("4.2.2");const ft=new Set(["unknown","unavailable","","none"]);function bt(t,e,i,a){const o={type:"poolwise/doses",start:i.toISOString(),end:a.toISOString()};return e&&(o.entry_id=e),t.callWS(o).then(t=>Array.isArray(t)?t.filter(t=>!t.discarded):[])}function vt(t,e){if(!t||!e)return;const i=t.states[e];return i&&!ft.has(i.state)?i:void 0}function wt(t,e){const i=vt(t,e);if(!i)return null;const a=Number(i.state);return Number.isFinite(a)?a:null}function yt(t,e){const i=vt(t,e);return i?"on"===i.state||"off"!==i.state&&null:null}async function xt(t,e,i,a){const o=e.filter(Boolean);if(!o.length)return{};return await t.callWS({type:"history/history_during_period",start_time:i.toISOString(),end_time:a.toISOString(),entity_ids:o,minimal_response:!0,no_attributes:!0,significant_changes_only:!1})||{}}function kt(t){const e=[];for(const i of t||[]){if(ft.has(i.s))continue;const t=Number(i.s);Number.isFinite(t)&&e.push({t:1e3*i.lu,v:t})}return e}function $t(t,e,i=t=>"on"===t){const a=[];let o=null;for(const e of t||[]){const t=1e3*e.lu,s=i(e.s);s&&null===o&&(o=t),s||null===o||(a.push({start:o,end:t}),o=null)}return null!==o&&a.push({start:o,end:e}),a}function At(t,e,i=240){if(t.length<=i)return t;const a=(e.end-e.start)/i,o=[];let s=0;for(let n=0;n<i;n++){const i=e.start+(n+1)*a;let r=0,l=0,d=1/0,h=-1/0;for(;s<t.length&&t[s].t<i;){const e=t[s].v;r+=e,l++,e<d&&(d=e),e>h&&(h=e),s++}l&&o.push({t:i-a/2,v:r/l,lo:d,hi:h})}return o}async function Mt(t,e,i,a,o,s){const n=e.filter(Boolean);if(!n.length)return{};return await t.callWS({type:"recorder/statistics_during_period",start_time:i.toISOString(),end_time:a.toISOString(),statistic_ids:n,period:o,types:s})||{}}function St(t){const e=[];for(const i of t||[])null!==i.change&&void 0!==i.change&&e.push({t:i.start,v:Math.max(i.change,0)});return e}function zt(t,e){let i=null;for(const a of t){if(a.t>e)break;i=a}return i}function Pt(t,e){let i=null,a=1/0;for(const o of t){const t=Math.abs(o.t-e);t<a&&(a=t,i=o)}return i}function Et(t,e){if(!t)return e;const[i,a,o]=t.split(":").map(Number);return Number.isFinite(i)?i+(a||0)/60+(o||0)/3600:e}const Ct=()=>"function"==typeof window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;let Nt="undefined"!=typeof navigator&&"number"==typeof navigator.hardwareConcurrency&&navigator.hardwareConcurrency<=4&&!function(t=navigator.userAgent||"",e=navigator.maxTouchPoints||0){return!!/iPhone|iPad|iPod/i.test(t)||/Macintosh/i.test(t)&&e>1}()||void 0,Lt=!1;const Tt=new Set;function jt(){return Nt}const Ft={loading:"Loading PoolWise…",error:"PoolWise is not available",error_hint:"Check that the integration is set up and loaded.",water:"Water",air:"Air",stale:"old reading",no_flow:"no flow",not_validated:"not validated",valid_in:"valid in {minutes} min",ago_hours:"{hours} h ago",ago_days:"{days} d ago",render_error:"PoolWise could not draw this card",pump_on:"Pump running",pump_off:"Pump stopped",pump_unknown:"Pump unknown",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancel boost",boost_left:"{time} left",urgency:"Urgent",interlock:"Dosing without flow",ph:"pH",orp:"ORP",setpoint:"setpoint",filtration:"Filtration today",done:"Done",solar:"Solar",grid:"Grid",pending:"Pending",deadline:"Deadline",hours_of:"{done} of {target} h",hours_max:"max {max} h",manual_mode:"Manual",manual_until:"{hours} h a day until {date}",manual_until_changed:"{hours} h a day until you change it",acid:"Acid",chlorine:"Chlorine",days_left:"{days} d left",low:"low",empty:"empty",blocked:"blocked",probes:"Probes",probe_ph:"pH probe",probe_orp:"ORP probe",confidence_high:"High confidence",confidence_medium:"Medium confidence",confidence_low:"Low confidence",recalibrate_in:"recalibrate in {days} d",recalibrate_overdue:"recalibration {days} d overdue",life_left:"{percent} % life",health_good:"in good shape",health_fair:"fair",health_worn:"worn",health_worn_kept:"judged worn at its last calibration, kept",validating:"new, being validated",tasks_title:"Tasks for you",weather_title:"Weather",weather_none:"No warnings or episodes in 48 h",weather_today:"today",weather_tomorrow:"tomorrow",weather_until:"{day} until {time}",weather_until_day:"until {day} {time}",weather_alert_line:"{level} warning for {kind}: {when}",alert_level_yellow:"Yellow",alert_level_orange:"Orange",alert_level_red:"Red",alert_kind_rain:"rain",alert_kind_storm:"thunderstorms",alert_kind_wind:"wind",alert_kind_heat:"heat",alert_kind_cold:"cold",alert_kind_coastal:"coastal events",alert_kind_dust:"dust",alert_kind_other:"adverse weather",episode_kind_heavy_rain:"Heavy rain",episode_kind_storm:"Thunderstorm",episode_kind_mud_rain:"Mud rain",episode_kind_wind:"Strong wind",episode_kind_heat:"Heat",episode_kind_frost:"Frost",weather_plan_adjusted:"plan adjusted",weather_plan_hours:"+{hours} h of filtration",weather_detail_alerts:"Official warnings",weather_detail_episodes:"Episodes",weather_detail_doing:"What PoolWise is doing",weather_detail_sources:"Sources",weather_do_hours:"+{hours} h of filtration today",weather_do_chlorine:"chlorine setpoint raised to {value} mV",weather_do_dosing:"dosing paused",weather_do_storm:"pump and dosing stopped by the thunderstorm",weather_do_frost:"frost protection armed from the forecast",weather_do_nothing:"Nothing for now.",weather_source_forecast:"Forecast",weather_source_alert_entities:"Warning entities",weather_source_aemet:"AEMET",weather_source_dust:"Dust (Open-Meteo)",weather_source_ok:"working",weather_source_failing:"{source} has no data: {reason}",weather_reason_key_expired:"key expired",weather_reason_key_rejected:"key rejected",weather_reason_unavailable:"not available",weather_reason_no_answer:"no answer",weather_key_expires:"AEMET: the key expires in {days} days",weather_key_expires_one:"AEMET: the key expires tomorrow",weather_leaf_wind:"Wind with leaves {day}: check the baskets afterwards",weather_leaf_wind_cleaner:"Wind with leaves {day}: check the pool cleaner afterwards",suction_title:"Suction",suction_question:"Where does the pump take its water from?",suction_note:"Change it when you move the valves: each position has its own clean-filter power.",suction_skimmers:"Skimmers",suction_main_drain:"Main drain",suction_cleaner:"Pool cleaner",suction_mixed:"Mixed",ed_weather_auto:"Automatic (only with something to tell)",ed_weather_always:"Always",ed_weather_off:"Hidden",cleaning_title:"Cleaning mode",cleaning_step:"step {step} of {steps}",cleaning_next:"Next",cleaning_more_time:"More time",cleaning_stop:"Stop",cleaning_floor_clean:"Floor is clean",cleaning_start:"Start cleaning mode",cleaning_start_waste:"Vacuum to waste",backwash_start:"Guided backwash",mud_yes:"Yes, it rained mud",mud_no:"No",task_done:"Done",calib_title:"Calibration",calib_next:"Next step",calib_wait:"Keep waiting",calib_anyway:"Calibrate anyway",calib_cancel:"Cancel",calib_reading:"reads {value}",model:"Model",model_learning:"Learning",temperature:"Temperature",consumption:"Product dosed",filtration_hours:"Filtration hours per day",dose:"dose",average:"average",pump_running_band:"pump running",ideal_band:"ideal band",no_data:"No data in this range",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 year",charts_title:"Pool charts",ed_entry:"PoolWise entry",ed_title:"Title",ed_theme:"Style",ed_theme_glass:"Dark glass",ed_theme_auto:"Follow the Home Assistant theme",ed_language:"Language",ed_language_auto:"Automatic (your profile, then the server)",ed_language_es:"Spanish",ed_language_en:"English",ed_range:"Default range",ed_show_pool:"Pool",ed_show_gauges:"pH and ORP gauges",ed_show_sparklines:"24 h mini charts",ed_show_timeline:"Filtration plan",ed_show_bottles:"Bottles",ed_show_probes:"Probes",ed_show_tasks:"Tasks for you",ed_show_explanation:"What it is doing and why",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperature",ed_show_consumption:"Product dosed",ed_show_filtration:"Filtration hours",ed_sections:"Sections",ed_only_entry:"(the only pool)",uv:"UV",dose_progress:"{product} {done}/{target} mL",dose_volume:"{product} {done} mL",dose_minutes:"{minutes} min",dose_last:"Last dose: {product} {volume} · {time}",dose_no_flow:"Dosing without flow",mixing_wait:"waiting for the {time} dose to mix · ~{minutes} min left",mixing_settle:"the {time} dose has mixed, waiting for a steady reading",mixing_paused:"{time} dose: the mixing goes on when the pump starts",pill_mixing:"{product}: {time} dose mixing · ~{minutes} min",pill_settle:"{product}: {time} dose mixed, measuring",pill_paused:"{product}: mixing paused, pump stopped",dose_origin:"Origin",dose_started:"Started",dose_ended:"Ended",dose_mode:"Mode",origin_poolwise_auto:"PoolWise automatic",origin_poolwise_manual:"PoolWise manual",origin_external:"External",origin_manual_log:"Poured by hand",mode_off:"Off",mode_shadow:"Shadow",mode_auto:"Automatic",suggest_add:"Add ~{amount} of {product}",suggest_half:"half now: {amount}",suggest_none:"No {product} needed",log_dose:"Log dose",log_confirm:"Save",log_cancel:"Cancel",log_volume:"Amount poured",alarm:"Alarm",ed_dosing_animation:"Dose animations",ed_anim_off:"Off (progress and texts only)",ed_anim_simple:"Simple (bubbles)",ed_anim_full:"Full (dosers, drops and bubbles)",ed_force_animation:"Always animate at this level (no slow-device check)",log_failed:"The dose could not be logged",ed_show_weather:"Weather (warnings, episodes and the air line)",pump_start_question:"Start a {hours} h boost?",pump_start_question_plain:"Start a boost?",pump_start_note:"The pump runs for that long, then PoolWise goes back to its plan.",pump_start:"Start boost",pump_cancel_question:"Cancel the boost?",pump_cancel_note:"PoolWise takes the pump back to its plan.",pump_reason_note:"Switching it off by hand would block today's filtration, so it is not offered here.",pump_back:"Back",pump_close:"Close",pump_failed:"The order could not be sent",bottle_unconfirmed:"{amount} counted without effect",ratio:"Learned dose response",ratio_acid:"{amount} mL per 0.1 pH",ratio_chlorine:"{amount} mL per 10 mV",ratio_configured:"configured {amount}",ed_show_pump_button:"Pump button (boost, with confirmation)",ed_show_ratio:"Learned dose response",ed_background_effects:"Background effects (waves and blur)",ed_effects_auto:"Automatic (light on slow devices)",ed_effects_full:"Full",ed_effects_light:"Light (slow waves, no blur)",ed_effects_off:"Off (still water, no blur)",ed_show_care:"Pool care (swimming, SolarSplit, balance, filter)",ed_show_cost:"Cost (today and this month)",swim_ok:"Safe to swim",swim_no:"Better not swim",solarsplit:"SolarSplit",coord_run:"keeps the pump running until {time} ({what})",coord_hold:"will not stop the pump until {time} ({what})",coord_refused:"request refused ({what}): {reason}",coord_unmanaged:"does not switch the pump now: {reason}",safety_stop:"Pump stopped for safety",safety_no_flow:"it was on and moved no water; check it and acknowledge",safety_no_power:"The pump was switched on and drew no power: check its manual switch or the circuit breaker. Until you acknowledge it, PoolWise switches it off whenever it is switched on.",safety_acknowledge:"Acknowledge",safety_acknowledged:"Safety stop acknowledged",safety_watching:"the warning goes by itself when the pump starts and draws power as usual",prime:"Prime",prime_stop:"Stop",prime_running:"Priming: {done} of {target} mL, outlet in a container",prime_progress:"Priming the {product} pump · {done} of {target} mL",prime_note:"Outlet in a container: it is not a dose",prime_question:"Prime the {product} pump?",prime_outlet:"Take the outlet tube out of the injector and put it in a container: what the pump moves must not reach the pipe.",prime_limits:"It runs for {volume} mL, {minutes} min at most, also with the filtration pump stopped.",prime_not_a_dose:"It is not counted as a dose, nor taken from the bottle.",prime_confirm:"The outlet is in a container: prime",scale_unconfirmed:"the last dose did not leave the bottle: air in the line or an empty bottle",probe_decalibrated:"not trusted: its product is not dosed",probe_acknowledged:"not trusted (acknowledged)",balance:"Water balance",alkalinity:"Alkalinity",alk_measured:"{value}, measured {date}",alk_estimated:"about {value}, estimated: test of {date} ({measured} ppm) + {added} ppm added",alk_low:"low",alk_high:"high: only so you know, nothing to add",alk_measure:"measure it and log the test",alk_waiting:"measure again 24 h after the increaser",alk_held_ph_first:"the pH goes first",alk_held_ph_unknown:"measure the pH first",alk_suggested:"add {grams} g of increaser",alk_wait_pump:"wait until the pump is running",alk_log:"Log increaser",alk_log_amount:"Increaser added",lsi:"LSI {value}",cya_high:"stabiliser {cya} ppm: keep free chlorine above {min} ppm",filter:"Filter",filter_since:"{hours} h of pump since it was cleaned",filter_deviation:"power {percent} %",tablets:"Tablets",tablets_left:"{count} in the floater, {days} d left",frost:"Frost",frost_on:"the pump runs so the water does not freeze",shock:"Shock",by_hand:"By hand",cost:"Cost",cost_today:"Today",cost_month:"This month",cost_electricity:"electricity {cost}",cost_product:"product {cost}",cost_solar:"{share} % solar",byhand_cost:"about {cost}",byhand_cost_cheapest:"about {cost}, the cheapest",byhand_liquid:"of liquid chlorine",byhand_granular:"of chlorine",byhand_acid:"of acid",byhand_acid_then_chlorine:"of liquid chlorine, after lowering the pH",byhand_measure:"Measure with the test kit",kit_button:"Analyse kit photo",kit_title:"Test kit photo",kit_tips_title:"For a photo that can be read",kit_tip_light:"Daylight, without direct sun",kit_tip_background:"A white background behind the kit",kit_tip_shadows:"No shadows or reflections on the tubes",kit_tip_strips:"Each tube in front of its colour strips",kit_tip_straight:"The camera straight on, the kit filling the photo",kit_take:"Take photo",kit_retake:"Another photo",kit_choose:"Choose photo",reading_settling:"still settling",kit_close:"Close",kit_uploading:"Sending the photo…",kit_analysing:"Reading the colours…",kit_analyse:"Analyse",kit_mark_next:"Touch the centre of: {name}",kit_mark_check:"Check the marks. To move one, drag it, or touch its name and then its place on the photo.",kit_mark_missing:"{count} marks to go",kit_tube:"{name} tube",kit_strip:"{name} strip {value}",kit_free_chlorine:"Chlorine",kit_ph:"pH",kit_name_free_chlorine:"Chlorine",kit_name_ph:"pH",kit_local:"By colour",kit_ai:"AI",kit_value:"{value} ± {doubt}",kit_ppm:"ppm",kit_between:"between {low} and {high}",kit_verdict_local:"The photo is good. Log this reading?",kit_verdict_agree:"Both readings agree. Log this reading?",kit_verdict_disagree:"The two readings do not agree: take another photo, or correct the values and log them.",kit_verdict_ai_failed:"The AI gave no answer; the reading by colour is good. Log it?",kit_verdict_retake:"The photo is doubtful: see what failed and take another one, or correct the values and log them.",kit_log:"Log",kit_logged:"Logged: {values}.",kit_fix_marks:"Move the marks",kit_issue_dark:"Little light: the photo is too dark. Go to a window or out into daylight.",kit_issue_overexposed:"Too much light: the photo is burnt. Keep the kit out of direct sun and switch the flash off.",kit_issue_glare:"Reflection on the {name} tube or its strips. Tilt the kit a little or move until the shine is gone.",kit_issue_no_match:"The colour of the {name} tube is far from every strip of its scale. Check the reagent, and that the mark is on the liquid.",kit_issue_strips:"The {name} strips cannot be told apart. Move their marks onto the centre of each strip.",kit_issue_zone:"The {name} tube or one of its strips was not found. Move their marks onto them.",kit_issue_off_scale:"The {name} tube is off its scale: the value is beyond the last strip.",kit_warn_high_chlorine:"Much chlorine: the pH tube may read false above 3 ppm",kit_warn_shake_tube:"The reagent in the chlorine tube is not mixed: shake it and take another photo.",kit_warn_above_scale:"{name}: above the last strip",kit_warn_below_scale:"{name}: below the first strip",kit_warn_no_white:"No white around the kit: the light could not be balanced",kit_error:"The photo could not be analysed",kit_error_expired:"The photo is no longer kept: take it again",kit_error_invalid:"That file is not a photo",kit_issue_shadow:"A shadow falls on part of the kit. Put all of it in the same light, away from the shadow of your hand or the phone.",kit_manual_title:"Log a test by hand",kit_manual_hint:"Write what you read on the kit. One of the two is enough.",kit_field_free_chlorine:"Free chlorine (ppm)",kit_field_ph:"pH",kit_doubtful:"The photo is doubtful: log these values all the same?",kit_log_anyway:"Log all the same",kit_cancel:"Cancel",kit_logged_chlorine:"free chlorine {value} ppm",kit_logged_ph:"pH {value}",kit_logged_task:"Task closed.",kit_error_values:"Write the free chlorine (0 to 50 ppm) or the pH (0 to 14)",kit_error_log:"The test could not be logged",kit_unsaved:"The test has not been saved",kit_found_high:"Kit found. Check that each mark is on its strip or its tube, and press Analyse.",kit_found_medium:"Kit found, but not for sure: review the marks before you analyse.",kit_found_doubtful:"The highlighted marks are the doubtful ones.",kit_not_found:"The kit was not found in the photo.",kit_reason_no_kit:"No test kit could be seen: both colour scales must be in the photo.",kit_reason_mirrored:"The photo looks mirrored (a front camera?): the scales are the wrong way round. It can be read, but check the marks.",kit_reason_covered:"A hand or an object seems to cover part of the scales. Hold the kit by its edges.",kit_reason_cut:"The kit is cut by the edge of the photo. Step back a little so that all of it is in.",kit_template:"These are the marks of the last photo. Check each one, move those that are off, and confirm.",kit_reviewed:"The marks are right",kit_reviewed_done:"Marks checked",kit_manual_marks:"Mark the kit by hand: touch each place as it is asked for.",kit_no_geometry:"This kit is marked by hand the first time. PoolWise learns where its strips are and finds them by itself from then on.",kit_locate:"Locate again",kit_locating:"Looking for the kit…",kit_forget:"Forget what was learned",kit_cropped:"The kit was small in the photo: it has been cut out from the original file for more detail.",kit_zoom_in:"Zoom in",kit_zoom_out:"Zoom out",kit_rotate:"Rotate 90°",kit_fit:"Fit",kit_whole:"View whole photo",kit_frame:"Frame the kit",kit_fine:"Fine rotation",kit_degrees:"{value}°",kit_pan_left:"Move left",kit_pan_right:"Move right",kit_pan_up:"Move up",kit_pan_down:"Move down",kit_view:"Photo of the kit. Arrow keys move it, plus and minus zoom.",kit_mark_move:"{name}. Drag it, or use the arrow keys.",kit_compare:"Compare by eye: {name}",kit_compare_hint:"Liquid above, strip below. Touch a strip, or the gap between two, to use that value.",kit_compare_liquid:"Liquid",kit_compare_between:"between {low} and {high}",kit_issue_small:"The kit is too small in the photo to read its strips. Get closer until it fills the photo.",kit_issue_blurred:"The photo is blurred. Hold the phone still, let it focus on the kit and take it again.",kit_issue_range:"The {name} tube is deeper in colour than its printed strips: it is at the strip before the last one or above it, and may be above the scale. Compare by eye in its row of colours and touch the value you see.",kit_or_more:"{value} or more",kit_more_than:"more than {value}",kit_issue_high_chlorine:"The chlorine is above its scale: the pH tube reads false with that much chlorine, so this pH is doubtful.",kit_warn_maybe_high_chlorine:"The chlorine may be above its scale: if it is very high, the pH tube may read false.",kit_warn_dilute:"Do not add chlorine. Repeat the measurement with the sample diluted by half with chlorine-free water, and multiply the chlorine you read by two.",kit_issue_shadow_scale:"A shadow falls on the {name} scale. Put the whole kit in the same light, away from the shadow of your hand or the phone.",kit_doubtful_some:"Doubtful: {names}. Log the values all the same? Only what is doubtful is kept as such.",task_log_manual:"Log by hand",task_not_logged:"No test has been logged: the task will come back in {hours} h. Log it with the photo or by hand.",filter_washed:"Filter washed",filter_basket:"Only the basket",filter_no:"No",notice_dismiss:"Dismiss",probe_reads:"probe {value}",correction:"correction {value}",correction_not_applied:"correction not applied",at_rest:"at rest",estimated:"estimated",pump_just_started:"pump just started",pump_just_stopped:"pump just stopped",pump_offset:"pump offset {value}",offset_auto:"automatic",offset_from_kit:"from water tests of {count} days",offset_kit_would:"water tests give {value}",offset_manual:"manual",offset_sample:"{count} sample",offset_samples:"{count} samples",offset_spread:"spread {value}",offset_last:"last {date}"},Dt={loading:"Cargando PoolWise…",error:"PoolWise no está disponible",error_hint:"Comprueba que la integración está configurada y cargada.",water:"Agua",air:"Aire",stale:"lectura antigua",no_flow:"sin caudal",not_validated:"sin validar",valid_in:"válido en {minutes} min",ago_hours:"hace {hours} h",ago_days:"hace {days} d",render_error:"PoolWise no ha podido dibujar esta tarjeta",pump_on:"Bomba en marcha",pump_off:"Bomba parada",pump_unknown:"Bomba desconocida",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancelar Boost",boost_left:"quedan {time}",urgency:"Urgente",interlock:"Dosificación sin caudal",ph:"pH",orp:"ORP",setpoint:"consigna",filtration:"Filtrado de hoy",done:"Hecho",solar:"Solar",grid:"Red",pending:"Pendiente",deadline:"Hora límite",hours_of:"{done} de {target} h",hours_max:"máx. {max} h",manual_mode:"Manual",manual_until:"{hours} h al día hasta el {date}",manual_until_changed:"{hours} h al día hasta que lo cambies",acid:"Ácido",chlorine:"Cloro",days_left:"{days} d restantes",low:"baja",empty:"vacía",blocked:"bloqueado",probes:"Sondas",probe_ph:"Sonda de pH",probe_orp:"Sonda de ORP",confidence_high:"Confianza alta",confidence_medium:"Confianza media",confidence_low:"Confianza baja",recalibrate_in:"recalibrar en {days} d",recalibrate_overdue:"recalibración atrasada {days} d",life_left:"{percent} % de vida",health_good:"en buen estado",health_fair:"regular",health_worn:"gastada",health_worn_kept:"dada por gastada en su última calibración, se conserva",validating:"nueva, en validación",tasks_title:"Tareas para ti",weather_title:"Tiempo",weather_none:"Sin avisos ni episodios en 48 h",weather_today:"hoy",weather_tomorrow:"mañana",weather_until:"{day} hasta las {time}",weather_until_day:"hasta el {day} a las {time}",weather_alert_line:"Aviso {level} por {kind}: {when}",alert_level_yellow:"amarillo",alert_level_orange:"naranja",alert_level_red:"rojo",alert_kind_rain:"lluvia",alert_kind_storm:"tormentas",alert_kind_wind:"viento",alert_kind_heat:"calor",alert_kind_cold:"frío",alert_kind_coastal:"fenómenos costeros",alert_kind_dust:"polvo",alert_kind_other:"fenómenos adversos",episode_kind_heavy_rain:"Lluvia fuerte",episode_kind_storm:"Tormenta",episode_kind_mud_rain:"Lluvia de barro",episode_kind_wind:"Viento fuerte",episode_kind_heat:"Calor",episode_kind_frost:"Helada",weather_plan_adjusted:"plan ajustado",weather_plan_hours:"+{hours} h de filtrado",weather_detail_alerts:"Avisos oficiales",weather_detail_episodes:"Episodios",weather_detail_doing:"Qué hace PoolWise",weather_detail_sources:"Fuentes",weather_do_hours:"+{hours} h de filtrado hoy",weather_do_chlorine:"consigna de cloro subida a {value} mV",weather_do_dosing:"dosificación en pausa",weather_do_storm:"bomba y dosificación paradas por la tormenta",weather_do_frost:"antiheladas armado por la previsión",weather_do_nothing:"Nada por ahora.",weather_source_forecast:"Previsión",weather_source_alert_entities:"Entidades de avisos",weather_source_aemet:"AEMET",weather_source_dust:"Polvo (Open-Meteo)",weather_source_ok:"en buen estado",weather_source_failing:"{source} sin datos: {reason}",weather_reason_key_expired:"clave caducada",weather_reason_key_rejected:"clave rechazada",weather_reason_unavailable:"no disponible",weather_reason_no_answer:"sin respuesta",weather_key_expires:"AEMET: la clave caduca en {days} días",weather_key_expires_one:"AEMET: la clave caduca mañana",weather_leaf_wind:"Viento con hojas {day}: revisa los cestos después",weather_leaf_wind_cleaner:"Viento con hojas {day}: revisa el limpiafondos después",suction_title:"Aspiración",suction_question:"¿De dónde aspira la bomba?",suction_note:"Cámbiala al mover las válvulas: cada posición tiene su propia potencia de filtro limpio.",suction_skimmers:"Skimmers",suction_main_drain:"Sumidero de fondo",suction_cleaner:"Limpiafondos",suction_mixed:"Mezcla",ed_weather_auto:"Automático (solo si hay algo que contar)",ed_weather_always:"Siempre",ed_weather_off:"Oculto",cleaning_title:"Modo limpieza",cleaning_step:"paso {step} de {steps}",cleaning_next:"Siguiente",cleaning_more_time:"Más tiempo",cleaning_stop:"Parar",cleaning_floor_clean:"El fondo está limpio",cleaning_start:"Iniciar modo limpieza",cleaning_start_waste:"Aspirar a desagüe",backwash_start:"Lavado guiado",mud_yes:"Sí, ha llovido barro",mud_no:"No",task_done:"Hecho",calib_title:"Calibración",calib_next:"Siguiente paso",calib_wait:"Seguir esperando",calib_anyway:"Calibrar igualmente",calib_cancel:"Cancelar",calib_reading:"lee {value}",model:"Modelo",model_learning:"Aprendiendo",temperature:"Temperatura",consumption:"Producto dosificado",filtration_hours:"Horas de filtrado por día",dose:"dosis",average:"media",pump_running_band:"bomba en marcha",ideal_band:"banda ideal",no_data:"Sin datos en este rango",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 año",charts_title:"Gráficas de la piscina",ed_entry:"Entrada de PoolWise",ed_title:"Título",ed_theme:"Estilo",ed_theme_glass:"Cristal oscuro",ed_theme_auto:"Seguir el tema de Home Assistant",ed_language:"Idioma",ed_language_auto:"Automático (tu perfil y, si no, el servidor)",ed_language_es:"Español",ed_language_en:"Inglés",ed_range:"Rango por defecto",ed_show_pool:"Piscina",ed_show_gauges:"Indicadores de pH y ORP",ed_show_sparklines:"Minigráficas de 24 h",ed_show_timeline:"Plan de filtrado",ed_show_bottles:"Garrafas",ed_show_probes:"Sondas",ed_show_tasks:"Tareas para ti",ed_show_explanation:"Qué está haciendo y por qué",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperatura",ed_show_consumption:"Producto dosificado",ed_show_filtration:"Horas de filtrado",ed_sections:"Secciones",ed_only_entry:"(la única piscina)",uv:"UV",dose_progress:"{product} {done}/{target} mL",dose_volume:"{product} {done} mL",dose_minutes:"{minutes} min",dose_last:"Última dosis: {product} {volume} · {time}",dose_no_flow:"Dosificando sin caudal",mixing_wait:"esperando la mezcla de la dosis de las {time} · faltan ~{minutes} min",mixing_settle:"la dosis de las {time} ya se ha mezclado, esperando una lectura estable",mixing_paused:"dosis de las {time}: la mezcla sigue cuando arranque la depuradora",pill_mixing:"{product}: mezcla de la dosis de las {time} · ~{minutes} min",pill_settle:"{product}: dosis de las {time} mezclada, midiendo",pill_paused:"{product}: mezcla en pausa, bomba parada",dose_origin:"Origen",dose_started:"Inicio",dose_ended:"Fin",dose_mode:"Modo",origin_poolwise_auto:"PoolWise automático",origin_poolwise_manual:"PoolWise manual",origin_external:"Externa",origin_manual_log:"Echada a mano",mode_off:"Apagado",mode_shadow:"Sombra",mode_auto:"Automático",suggest_add:"Echa ~{amount} de {product}",suggest_half:"la mitad ahora: {amount}",suggest_none:"No hace falta {product}",log_dose:"Apuntar dosis",log_confirm:"Guardar",log_cancel:"Cancelar",log_volume:"Cantidad echada",alarm:"Alarma",ed_dosing_animation:"Animaciones de dosis",ed_anim_off:"Desactivadas (solo progreso y textos)",ed_anim_simple:"Simple (burbujas)",ed_anim_full:"Completa (dosificadores, gotas y burbujas)",ed_force_animation:"Animar siempre a este nivel (sin detección de dispositivo lento)",log_failed:"No se ha podido apuntar la dosis",ed_show_weather:"Tiempo (avisos, episodios y la línea del aire)",pump_start_question:"¿Iniciar un Boost de {hours} h?",pump_start_question_plain:"¿Iniciar un Boost?",pump_start_note:"La bomba funciona ese tiempo y después PoolWise vuelve a su plan.",pump_start:"Iniciar Boost",pump_cancel_question:"¿Cancelar el Boost?",pump_cancel_note:"PoolWise devuelve la bomba a su plan.",pump_reason_note:"Apagarla a mano bloquearía el filtrado de hoy, por eso no se ofrece aquí.",pump_back:"Volver",pump_close:"Cerrar",pump_failed:"No se ha podido enviar la orden",bottle_unconfirmed:"{amount} contados sin efecto",ratio:"Respuesta aprendida a la dosis",ratio_acid:"{amount} mL por 0,1 pH",ratio_chlorine:"{amount} mL por 10 mV",ratio_configured:"configurado {amount}",ed_show_pump_button:"Botón de la bomba (Boost, con confirmación)",ed_show_ratio:"Respuesta aprendida a la dosis",ed_background_effects:"Efectos de fondo (olas y desenfoque)",ed_effects_auto:"Automático (ligero en dispositivos lentos)",ed_effects_full:"Completo",ed_effects_light:"Ligero (olas lentas, sin desenfoque)",ed_effects_off:"Desactivado (agua quieta, sin desenfoque)",ed_show_care:"Cuidado de la piscina (baño, SolarSplit, equilibrio, filtro)",ed_show_cost:"Coste (hoy y este mes)",swim_ok:"Apta para el baño",swim_no:"Mejor no bañarse",solarsplit:"SolarSplit",coord_run:"mantiene la bomba en marcha hasta las {time} ({what})",coord_hold:"no parará la bomba hasta las {time} ({what})",coord_refused:"petición rechazada ({what}): {reason}",coord_unmanaged:"no maneja la bomba ahora: {reason}",safety_stop:"Bomba parada por seguridad",safety_no_flow:"estaba encendida y no movía agua; revísala y confirma",safety_no_power:"La bomba se encendió y no consumía: revisa el interruptor manual o el magnetotérmico. Hasta que lo reconozcas, PoolWise la apaga cada vez que se enciende.",safety_acknowledge:"Reconocer",safety_acknowledged:"Parada de seguridad reconocida",safety_watching:"el aviso se quita solo cuando la bomba arranque y consuma con normalidad",prime:"Cebar",prime_stop:"Parar",prime_running:"Cebando: {done} de {target} mL, salida en un recipiente",prime_progress:"Cebando la bomba de {product} · {done} de {target} mL",prime_note:"Salida en un recipiente: no es una dosis",prime_question:"¿Cebar la bomba de {product}?",prime_outlet:"Saca el tubo de salida del inyector y ponlo en un recipiente: lo que mueva la bomba no debe llegar a la tubería.",prime_limits:"Funciona {volume} mL, {minutes} min como máximo, también con la bomba de filtración parada.",prime_not_a_dose:"No se cuenta como dosis ni se descuenta de la garrafa.",prime_confirm:"La salida está en un recipiente: cebar",scale_unconfirmed:"la última dosis no salió de la garrafa: aire en el conducto o garrafa vacía",probe_decalibrated:"no fiable: su producto no se dosifica",probe_acknowledged:"no fiable (confirmado)",balance:"Equilibrio del agua",alkalinity:"Alcalinidad",alk_measured:"{value}, medida el {date}",alk_estimated:"unos {value}, estimada: análisis del {date} ({measured} ppm) + {added} ppm añadidos",alk_low:"baja",alk_high:"alta: solo para que lo sepas, no hay que añadir nada",alk_measure:"mídela y anota el análisis",alk_waiting:"vuelve a medir a las 24 h del elevador",alk_held_ph_first:"primero va el pH",alk_held_ph_unknown:"mide antes el pH",alk_suggested:"añade {grams} g de elevador",alk_wait_pump:"espera a que la bomba esté en marcha",alk_log:"Anotar elevador",alk_log_amount:"Elevador añadido",lsi:"LSI {value}",cya_high:"estabilizante {cya} ppm: mantén el cloro libre por encima de {min} ppm",filter:"Filtro",filter_since:"{hours} h de bomba desde la limpieza",filter_deviation:"potencia {percent} %",tablets:"Pastillas",tablets_left:"{count} en el dosificador, quedan {days} d",frost:"Heladas",frost_on:"la bomba funciona para que el agua no se hiele",shock:"Choque",by_hand:"A mano",cost:"Coste",cost_today:"Hoy",cost_month:"Este mes",cost_electricity:"electricidad {cost}",cost_product:"producto {cost}",cost_solar:"{share} % solar",byhand_cost:"unos {cost}",byhand_cost_cheapest:"unos {cost}, lo más barato",byhand_liquid:"de cloro líquido",byhand_granular:"de cloro",byhand_acid:"de ácido",byhand_acid_then_chlorine:"de cloro líquido, después de bajar el pH",byhand_measure:"Mide con el kit",kit_button:"Analizar foto del kit",kit_title:"Foto del kit",kit_tips_title:"Para una foto que se pueda leer",kit_tip_light:"Luz de día, sin sol directo",kit_tip_background:"Fondo blanco detrás del kit",kit_tip_shadows:"Sin sombras ni reflejos en los tubos",kit_tip_strips:"Cada tubo delante de sus franjas de color",kit_tip_straight:"La cámara de frente y el kit llenando la foto",kit_take:"Hacer foto",kit_retake:"Otra foto",kit_choose:"Elegir foto",reading_settling:"asentándose",kit_close:"Cerrar",kit_uploading:"Enviando la foto…",kit_analysing:"Leyendo los colores…",kit_analyse:"Analizar",kit_mark_next:"Toca el centro de: {name}",kit_mark_check:"Revisa las marcas. Para mover una, arrástrala, o toca su nombre y después su sitio en la foto.",kit_mark_missing:"Faltan {count} marcas",kit_tube:"tubo de {name}",kit_strip:"franja {value} de {name}",kit_free_chlorine:"cloro",kit_ph:"pH",kit_name_free_chlorine:"Cloro",kit_name_ph:"pH",kit_local:"Por color",kit_ai:"IA",kit_value:"{value} ± {doubt}",kit_ppm:"ppm",kit_between:"entre {low} y {high}",kit_verdict_local:"La foto es buena. ¿Anotar esta lectura?",kit_verdict_agree:"Las dos lecturas coinciden. ¿Anotar esta lectura?",kit_verdict_disagree:"Las dos lecturas no coinciden: haz otra foto, o corrige los valores y anótalos.",kit_verdict_ai_failed:"La IA no ha respondido; la lectura por color es buena. ¿Anotarla?",kit_verdict_retake:"La foto es dudosa: mira qué ha fallado y haz otra, o corrige los valores y anótalos.",kit_log:"Anotar",kit_logged:"Anotado: {values}.",kit_fix_marks:"Mover las marcas",kit_issue_dark:"Poca luz: la foto está demasiado oscura. Acércate a una ventana o sal a la luz de día.",kit_issue_overexposed:"Demasiada luz: la foto está quemada. Evita el sol directo y apaga el flash.",kit_issue_glare:"Reflejo en el tubo de {name} o en sus franjas. Inclina un poco el kit o muévete hasta que desaparezca el brillo.",kit_issue_no_match:"El color del tubo de {name} queda lejos de todas las franjas de su escala. Comprueba el reactivo y que la marca está sobre el líquido.",kit_issue_strips:"Las franjas de {name} no se distinguen. Mueve sus marcas al centro de cada franja.",kit_issue_zone:"No se ha encontrado el tubo de {name} o una de sus franjas. Mueve sus marcas encima.",kit_issue_off_scale:"El tubo de {name} se sale de su escala: el valor está más allá de la última franja.",kit_warn_high_chlorine:"Mucho cloro: el tubo de pH puede dar lecturas falsas por encima de 3 ppm",kit_warn_shake_tube:"El reactivo del tubo de cloro no está mezclado: agítalo y haz otra foto.",kit_warn_above_scale:"{name}: por encima de la última franja",kit_warn_below_scale:"{name}: por debajo de la primera franja",kit_warn_no_white:"No hay blanco alrededor del kit: no se ha podido equilibrar la luz",kit_error:"No se ha podido analizar la foto",kit_error_expired:"La foto ya no se conserva: hazla otra vez",kit_error_invalid:"Ese fichero no es una foto",kit_issue_shadow:"Hay una sombra sobre parte del kit. Ponlo entero a la misma luz, sin la sombra de tu mano ni del móvil.",kit_manual_title:"Anotar un análisis a mano",kit_manual_hint:"Escribe lo que has leído en el kit. Basta con uno de los dos.",kit_field_free_chlorine:"Cloro libre (ppm)",kit_field_ph:"pH",kit_doubtful:"La foto es dudosa: ¿anotar estos valores de todas formas?",kit_log_anyway:"Anotar de todas formas",kit_cancel:"Cancelar",kit_logged_chlorine:"cloro libre {value} ppm",kit_logged_ph:"pH {value}",kit_logged_task:"Tarea cerrada.",kit_error_values:"Escribe el cloro libre (de 0 a 50 ppm) o el pH (de 0 a 14)",kit_error_log:"No se ha podido anotar el análisis",kit_unsaved:"El análisis no se ha guardado",kit_found_high:"Kit localizado. Comprueba que cada marca está sobre su franja o su tubo y pulsa Analizar.",kit_found_medium:"Kit localizado, pero sin seguridad: revisa las marcas antes de analizar.",kit_found_doubtful:"Las marcas resaltadas son las dudosas.",kit_not_found:"No se ha encontrado el kit en la foto.",kit_reason_no_kit:"No se ve ningún kit: las dos escalas de color tienen que salir en la foto.",kit_reason_mirrored:"La foto parece en espejo (¿cámara frontal?): las escalas salen al revés. Se puede leer, pero revisa las marcas.",kit_reason_covered:"Una mano o un objeto parece tapar parte de las escalas. Sujeta el kit por los bordes.",kit_reason_cut:"El kit está cortado por el borde de la foto. Aléjate un poco para que salga entero.",kit_template:"Estas son las marcas de la última foto. Revisa cada una, mueve las que no estén en su sitio y confírmalo.",kit_reviewed:"Las marcas están bien",kit_reviewed_done:"Marcas revisadas",kit_manual_marks:"Marca el kit a mano: toca cada sitio según se pide.",kit_no_geometry:"Este kit se marca a mano la primera vez. PoolWise aprende dónde están sus franjas y desde entonces las encuentra solo.",kit_locate:"Localizar de nuevo",kit_locating:"Buscando el kit…",kit_forget:"Olvidar lo aprendido",kit_cropped:"El kit salía pequeño en la foto: se ha recortado del archivo original para tener más detalle.",kit_zoom_in:"Acercar",kit_zoom_out:"Alejar",kit_rotate:"Girar 90°",kit_fit:"Ajustar",kit_whole:"Ver foto entera",kit_frame:"Encuadrar el kit",kit_fine:"Giro fino",kit_degrees:"{value}°",kit_pan_left:"Mover a la izquierda",kit_pan_right:"Mover a la derecha",kit_pan_up:"Mover arriba",kit_pan_down:"Mover abajo",kit_view:"Foto del kit. Las flechas la mueven; más y menos cambian el zoom.",kit_mark_move:"{name}. Arrástrala o usa las flechas.",kit_compare:"Comparar a ojo: {name}",kit_compare_hint:"Arriba el líquido, abajo la franja. Toca una franja, o el hueco entre dos, para usar ese valor.",kit_compare_liquid:"Líquido",kit_compare_between:"entre {low} y {high}",kit_issue_small:"El kit sale demasiado pequeño para leer sus franjas. Acércate hasta que llene la foto.",kit_issue_blurred:"La foto está movida o desenfocada. Sujeta bien el móvil, deja que enfoque el kit y repítela.",kit_issue_range:"El tubo de {name} tiene un color más intenso que sus franjas impresas: está en la penúltima franja o por encima, y puede estar por encima de la escala. Compara a ojo en su fila de colores y toca el valor que veas.",kit_or_more:"{value} o más",kit_more_than:"más de {value}",kit_issue_high_chlorine:"El cloro está por encima de su escala: con tanto cloro el tubo de pH da lecturas falsas, así que este pH es dudoso.",kit_warn_maybe_high_chlorine:"El cloro puede estar por encima de su escala: si es muy alto, el tubo de pH puede dar lecturas falsas.",kit_warn_dilute:"No añadas cloro. Repite la medición diluyendo la muestra a la mitad con agua sin cloro y multiplica por dos el cloro que leas.",kit_issue_shadow_scale:"Hay una sombra sobre la escala de {name}. Pon el kit entero a la misma luz, sin la sombra de tu mano ni del móvil.",kit_doubtful_some:"Dudoso: {names}. ¿Anotar los valores de todas formas? Solo lo dudoso se guarda como tal.",task_log_manual:"Anotar a mano",task_not_logged:"No hay ningún análisis anotado: la tarea volverá en {hours} h. Anótalo con la foto o a mano.",filter_washed:"Filtro lavado",filter_basket:"Solo el cestillo",filter_no:"No",notice_dismiss:"Cerrar aviso",probe_reads:"sonda {value}",correction:"corrección {value}",correction_not_applied:"corrección sin aplicar",at_rest:"en reposo",estimated:"estimado",pump_just_started:"bomba recién arrancada",pump_just_stopped:"bomba recién parada",pump_offset:"desfase con la bomba {value}",offset_auto:"automático",offset_from_kit:"por análisis del kit de {count} días",offset_kit_would:"los análisis del kit dan {value}",offset_manual:"manual",offset_sample:"{count} muestra",offset_samples:"{count} muestras",offset_spread:"dispersión {value}",offset_last:"última {date}"},Ht={en:{boost:"Boost",running:"Filtering",pending:"Hours pending",guaranteed_done:"Guaranteed hours done",done:"Done for today"},es:{boost:"Boost",running:"Filtrando",pending:"Horas pendientes",guaranteed_done:"Horas garantizadas hechas",done:"Hecho por hoy"}},qt={en:{off:"Off",management_off:"Automatic management off",not_configured:"Dose actions not set",pump_off:"Waiting for the pump",waiting_flow:"Waiting for flow",reading_settling:"Reading settling",no_reading:"No reading",stale_reading:"Reading too old",out_of_range:"Reading not credible",verifying:"Probe being checked",dosing:"Dosing",mixing:"Mixing",blocked:"Blocked",in_range:"Fine",cannot_correct:"Cannot correct",ph_first:"pH goes first",ph_too_high:"pH too high",low_confidence:"Probe not trusted",bottle_empty:"Bottle empty",waiting_other:"Pause between products",daily_limit:"Daily limit reached",would_dose:"Would dose (shadow)",dose_requested:"Dose requested",retry_wait:"Waiting to retry",waiting_hold:"Waiting for SolarSplit",hold_rejected:"Pump not guaranteed",stop_soon:"The pump stops soon",waiting_evening:"Waiting for dusk",scale_unconfirmed:"Dose not confirmed by the scale",safety_stop:"Pump stopped for safety",awaiting_check:"Waiting for a check",chlorine_cap:"At the chlorine cap",rain_pause:"Paused while it rains",cleaning:"Paused for the cleaning"},es:{off:"Apagado",management_off:"Gestión automática apagada",not_configured:"Acciones de dosis sin configurar",pump_off:"Esperando a la bomba",waiting_flow:"Esperando caudal",reading_settling:"Lectura asentándose",no_reading:"Sin lectura",stale_reading:"Lectura antigua",out_of_range:"Lectura no creíble",verifying:"Verificando la sonda",dosing:"Dosificando",mixing:"Mezclando",blocked:"Bloqueado",in_range:"Correcto",cannot_correct:"No puede corregir",ph_first:"Primero el pH",ph_too_high:"pH demasiado alto",low_confidence:"Sonda no fiable",bottle_empty:"Garrafa vacía",waiting_other:"Pausa entre productos",daily_limit:"Tope diario alcanzado",would_dose:"Dosificaría (sombra)",dose_requested:"Dosis pedida",retry_wait:"Esperando para reintentar",waiting_hold:"Esperando a SolarSplit",hold_rejected:"Bomba no garantizada",stop_soon:"La bomba se para pronto",waiting_evening:"Esperando al atardecer",scale_unconfirmed:"Dosis sin confirmar por la báscula",safety_stop:"Bomba parada por seguridad",awaiting_check:"Esperando una comprobación",chlorine_cap:"En el tope de cloro",rain_pause:"En pausa mientras llueve",cleaning:"En pausa por la limpieza"}},Rt={coordination:{en:{independent:"Independent",proposed:"Cooperative mode available",cooperative:"Cooperative",degraded:"Connection lost"},es:{independent:"Independiente",proposed:"Modo cooperativo disponible",cooperative:"Cooperativo",degraded:"Conexión perdida"}},request:{en:{boost:"boost",dose:"a dose",dose_acid:"the acid dose",dose_chlorine:"the chlorine dose",reading:"a fresh reading",shock:"shock chlorination",frost:"frost protection"},es:{boost:"boost",dose:"una dosis",dose_acid:"la dosis de ácido",dose_chlorine:"la dosis de cloro",reading:"una lectura fresca",shock:"cloración de choque",frost:"protección antiheladas"}},swim:{en:{ph_out_of_range:"pH out of range",orp_out_of_range:"ORP out of range",no_reading:"no recent reading",recent_dose:"a product was just dosed",not_mixed:"the last dose has not mixed yet",shock:"shock chlorination under way",free_chlorine_high:"free chlorine too high",safety_stop:"the pump is stopped for safety"},es:{ph_out_of_range:"pH fuera de rango",orp_out_of_range:"ORP fuera de rango",no_reading:"sin lectura reciente",recent_dose:"se acaba de dosificar producto",not_mixed:"la última dosis aún no se ha mezclado",shock:"cloración de choque en curso",free_chlorine_high:"cloro libre demasiado alto",safety_stop:"la bomba está parada por seguridad"}},balance:{en:{balanced:"balanced",slightly_corrosive:"slightly corrosive",slightly_scaling:"slightly scaling",corrosive:"corrosive",scaling:"scaling",unknown:"not enough data"},es:{balanced:"equilibrada",slightly_corrosive:"algo corrosiva",slightly_scaling:"algo incrustante",corrosive:"corrosiva",scaling:"incrustante",unknown:"faltan datos"}},filter:{en:{ok:"clean",getting_dirty:"getting dirty",clogged:"needs cleaning",no_flow:"no flow",learning:"learning the clean power"},es:{ok:"limpio",getting_dirty:"ensuciándose",clogged:"hay que limpiarlo",no_flow:"sin caudal",learning:"aprendiendo la potencia en limpio"}},shock:{en:{pending:"waiting for the night and the pH",dosing:"dosing",active:"under way"},es:{pending:"esperando a la noche y al pH",dosing:"dosificando",active:"en curso"}},refusal:{en:{water_heater_priority:"hot water comes first right now",safety_stop:"the pump is stopped for safety",grid_limit:"the grid limit would be exceeded",shadow:"the load is in shadow mode in SolarSplit",unmanaged:"SolarSplit does not manage the load",paused:"SolarSplit is paused",blocked:"the load is blocked in SolarSplit",manual:"the pump was switched by hand",unavailable:"the pump switch is unavailable",expired:"the request arrived too late",invalid:"SolarSplit did not understand the request",not_supported:"SolarSplit does not support this request",too_short:"the pump was only guaranteed for less than the dose takes",dose_too_long:"the dose takes longer than the longest hold allowed",no_answer:"SolarSplit did not answer",not_sent:"the request could not be sent",stop_notice:"the pump is about to stop",rejected:"SolarSplit refused it"},es:{water_heater_priority:"el agua caliente va primero ahora mismo",safety_stop:"la bomba está parada por seguridad",grid_limit:"se superaría el límite de red",shadow:"la carga está en modo sombra en SolarSplit",unmanaged:"SolarSplit no gestiona la carga",paused:"SolarSplit está en pausa",blocked:"la carga está bloqueada en SolarSplit",manual:"la bomba se ha accionado a mano",unavailable:"el interruptor de la bomba no está disponible",expired:"la petición llegó demasiado tarde",invalid:"SolarSplit no ha entendido la petición",not_supported:"SolarSplit no admite esta petición",too_short:"solo se garantizaba la bomba menos de lo que dura la dosis",dose_too_long:"la dosis dura más que la retención máxima permitida",no_answer:"SolarSplit no ha contestado",not_sent:"no se ha podido enviar la petición",stop_notice:"la bomba está a punto de pararse",rejected:"SolarSplit la ha rechazado"}}};function Ot(t,e,i){var a,o,s;const n=Ut(t)?"es":"en",r=String(null!=i?i:"");return null!==(s=null===(o=null===(a=Rt[e])||void 0===a?void 0:a[n])||void 0===o?void 0:o[r])&&void 0!==s?s:r.replace(/_/g," ")}function Bt(t){const e=(t||"").toLowerCase();return e.startsWith("es")||e.startsWith("en")}function Ut(t){return t.toLowerCase().startsWith("es")}function Wt(t){var e;return(null===(e=null==t?void 0:t.locale)||void 0===e?void 0:e.language)||(null==t?void 0:t.language)||void 0}function It(t,e){var i;if("es"===e||"en"===e)return e;const a=Wt(t);if(Bt(a))return a;const o=null===(i=null==t?void 0:t.config)||void 0===i?void 0:i.language;return Bt(o)?o:"en"}function Vt(t,e,i={}){var a,o;let s=null!==(o=null!==(a=(Ut(t)?Dt:Ft)[e])&&void 0!==a?a:Ft[e])&&void 0!==o?o:e;for(const[t,e]of Object.entries(i))s=s.replace(`{${t}}`,String(e));return s}function Gt(t,e,i=1){if(null==e||!Number.isFinite(e))return"—";const a=e.toFixed(i);return Ut(t)?a.replace(".",","):a}const Kt="undefined"!=typeof CSS&&"function"==typeof CSS.supports&&CSS.supports("container-type","inline-size");let Xt;class Yt extends mt{constructor(){super(...arguments),this._failed=!1,this._slow=!0===jt(),this._loading=!1,this._retryAt=0}get _lang(){var t;return It(this.hass,null===(t=this._config)||void 0===t?void 0:t.language)}connectedCallback(){var t;super.connectedCallback(),!0===jt()&&(this._slow=!0),this._stopListening=(t=()=>{this._slow=!0},Tt.add(t),()=>{Tt.delete(t)}),function(){if(void 0===Xt){if(!document.body)return!0;const t=document.createElement("div");t.style.cssText="display:flex;flex-direction:column;row-gap:1px;position:absolute;visibility:hidden",t.appendChild(document.createElement("div")),t.appendChild(document.createElement("div")),document.body.appendChild(t),Xt=1===t.scrollHeight,document.body.removeChild(t)}return Xt}()||this.classList.add("pw-no-gap"),Kt||!("ResizeObserver"in window)||this._sizer||(this._sizer=new ResizeObserver(t=>{const e=t[0].contentRect.width;e&&(this.classList.toggle("pw-wide",e>=this.breakpoints.wide),this.classList.toggle("pw-narrow",e<=this.breakpoints.narrow))}),this._sizer.observe(this))}disconnectedCallback(){var t;super.disconnectedCallback(),null===(t=this._stopListening)||void 0===t||t.call(this),this._stopListening=void 0,this._sizer&&(this._sizer.disconnect(),this._sizer=void 0)}render(){this._drawn=this._snapshot();try{const t=this.renderCard();return this._lastError=void 0,t}catch(t){const e=t instanceof Error?t.message:String(t);return e!==this._lastError&&(this._lastError=e,console.error("PoolWise: the card could not be drawn",t)),Y`<ha-card>
        <div class="message">
          <b>${Vt(this._lang,"render_error")}</b>
          <code>${e}</code>
        </div>
      </ha-card>`}}languageChanged(){var t;const e=this._drawn;return!e||(e.language!==It(this.hass,null===(t=this._config)||void 0===t?void 0:t.language)||e.profile!==Wt(this.hass))}_watched(){if(!this._pool)return[];const t=[],e=[...Object.values(this._pool.entities),...Object.values(this._pool.sources),...this.extraEntities()];for(const i of e)i&&t.push(i);return t}_snapshot(){var t;const e=this._watched(),i=this.hass?this.hass.states:void 0;return{ids:e,states:e.map(t=>i?i[t]:void 0),language:It(this.hass,null===(t=this._config)||void 0===t?void 0:t.language),profile:Wt(this.hass)}}extraEntities(){return[]}poolReady(){}willUpdate(t){var e;if(t.has("_config")){const t="auto"===(null===(e=this._config)||void 0===e?void 0:e.theme)?"auto":"glass";this.getAttribute("theme")!==t&&this.setAttribute("theme",t)}const i=this.effects();this.getAttribute("effects")!==i&&this.setAttribute("effects",i),this._maybeLoad()}effects(){var t;const e=null===(t=this._config)||void 0===t?void 0:t.background_effects;return"full"===e||"light"===e||"off"===e?e:Ct()?"off":this._slow||!0===jt()||function(t=navigator.userAgent||""){if(!/Android/i.test(t))return!1;const e=/Chrome\/(\d+)/.exec(t);return!!e&&((/;\s*wv\)/.test(t)||/Version\/\d+\.\d+ Chrome\//.test(t))&&Number(e[1])<100)}()?"light":"full"}syncDark(){var t,e;const i=!0===(null===(e=null===(t=this.hass)||void 0===t?void 0:t.themes)||void 0===e?void 0:e.darkMode);this.hasAttribute("dark")!==i&&this.toggleAttribute("dark",i)}shouldUpdate(t){if(this.syncDark(),t.size>1||!t.has("hass"))return!0;const e=this._drawn;if(!(e&&t.get("hass")&&this.hass&&this._pool))return!0;if(this.languageChanged())return!0;const i=this._watched();if(i.length!==e.ids.length)return!0;const a=this.hass.states;for(let t=0;t<i.length;t++)if(i[t]!==e.ids[t]||a[i[t]]!==e.states[t])return!0;return!1}_maybeLoad(){if(!this.hass||!this._config||this._loading)return;const t=this._config.entry_id||null;this._pool&&this._loadedEntry===t||this._failed&&this._loadedEntry===t&&Date.now()<this._retryAt||(this._loading=!0,this._loadedEntry=t,function(t,e){const i={type:"poolwise/config"};return e&&(i.entry_id=e),t.callWS(i)}(this.hass,t||void 0).then(t=>{this._pool=t,this._failed=!1,this.poolReady()}).catch(()=>{this._pool=void 0,this._failed=!0,this._retryAt=Date.now()+3e4,window.setTimeout(()=>this.requestUpdate(),30100)}).finally(()=>{this._loading=!1}))}eid(t){var e;return null===(e=this._pool)||void 0===e?void 0:e.entities[t]}entity(t){return vt(this.hass,this.eid(t))}value(t){return wt(this.hass,this.eid(t))}on(t){return yt(this.hass,this.eid(t))}stateText(t){var e,i,a,o;const s=this.entity(t);if(!s)return null;const n=function(t,e,i){const a=Ut(t)?"es":"en";return"filtration_status"===e?Ht[a][i]:"acid_status"===e||"chlorine_status"===e?qt[a][i]:void 0}(this._lang,t,s.state);if(n&&!function(t,e){return!(!t||!e)&&t.toLowerCase().split("-")[0]===e.toLowerCase().split("-")[0]}(this._lang,Wt(this.hass)))return n;try{return null!==(o=null!==(a=null===(i=null===(e=this.hass)||void 0===e?void 0:e.formatEntityState)||void 0===i?void 0:i.call(e,s))&&void 0!==a?a:n)&&void 0!==o?o:s.state}catch{return null!=n?n:s.state}}}function Qt(t,e,i){const a=i.map(([t,e])=>`${t}{${e}}`).join(""),o=i.map(([t,i])=>`${(t=>t.split(",").map(t=>`:host(.${e}) ${t.trim()}`).join(","))(t)}{${i}}`).join("");return c(`@container ${t}{${a}}${o}`)}function Zt(t){return c(t.map(([t,e,i])=>`:host(.pw-no-gap) ${t}{margin-${e}:${i}px}`).join(""))}Yt.properties={hass:{attribute:!1},_config:{state:!0},_pool:{state:!0},_failed:{state:!0},_slow:{state:!0}};const Jt=c("--pw-bg:linear-gradient(150deg,rgba(16,34,54,0.95) 0%,rgba(8,20,36,0.93) 55%,rgba(6,26,40,0.94) 100%)"),te=p`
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
      ${Jt};
    }
  }
  /* Background effects light and off: no blur anywhere. */
  :host([effects="light"]),
  :host([effects="off"]) {
    --pw-blur: none;
  }
  :host([effects="light"]:not([theme="auto"])),
  :host([effects="off"]:not([theme="auto"])) {
    ${Jt};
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
  ${Zt([[".header > * + *","left",8],[".chip > .dot","right",6],[".chip > svg","right",6]])}
`;function ee(t,e,i,a){if(!Number.isFinite(t)||!Number.isFinite(e)||t>e)return[0,1];const o=Math.max(Math.abs(t),Math.abs(e)),s=e-t,n=s<=1e-9*o?Math.max(Number.isFinite(a)&&a>0?a:.5,1e-6*o):s*i,r=t-n,l=e+n;return Number.isFinite(r)&&Number.isFinite(l)&&l>r?[r,l]:[0,1]}function ie(t,e,i=4){var a;if(!Number.isFinite(t)||!Number.isFinite(e)||t>e||!(i>0))return[];const o=e-t;if(!Number.isFinite(o))return[];const s=(o||1)/i,n=10**Math.floor(Math.log10(s)),r=null!==(a=[1,2,2.5,5,10].map(t=>t*n).find(t=>t>=s))&&void 0!==a?a:s;if(!Number.isFinite(r)||r<=0)return[];const l=Math.ceil(t/r)*r;if(!Number.isFinite(l))return[];if(l+r===l)return l<=e?[l]:[];const d=Math.min(Math.floor((e+1e-6*r-l)/r),11),h=Math.min(Math.max(Math.ceil(-Math.log10(r))+1,6),20),c=[];for(let t=0;t<=d;t++)c.push(Number((l+t*r).toFixed(h)));return c}const ae=36e5,oe=864e5,se=3e5,ne=["24h","7d","30d","1y"],re={"24h":{length:oe,lines:null,history:!0,doses:"hour",bars:"hour",barMs:ae,filtration:"day",filtrationLength:7*oe},"7d":{length:7*oe,lines:"5minute",history:!0,doses:"hour",bars:"day",barMs:oe,filtration:"day",filtrationLength:7*oe},"30d":{length:30*oe,lines:"hour",history:!1,doses:"hour",bars:"day",barMs:oe,filtration:"day",filtrationLength:30*oe},"1y":{length:365*oe,lines:"day",history:!1,doses:"day",bars:"week",barMs:7*oe,filtration:"week",filtrationLength:365*oe}};function le(t){const e=t.length>1?Math.abs(t[1]-t[0]):1;return e>=1?0:e>=.1?1:2}class de extends Yt{constructor(){super(...arguments),this._range="24h",this._hover=null,this._width=0,this._busy=!1,this._loadedAt=0,this._request=0,this.breakpoints={wide:560,narrow:559}}static getConfigElement(){return document.createElement("poolwise-chart-card-editor")}static getStubConfig(){return{theme:"glass",range:"24h"}}setConfig(t){var e;if(!t)throw new Error("Invalid configuration");const i=null===(e=this._config)||void 0===e?void 0:e.range;this._config&&!1!==this._config.show_ratio!=(!1!==t.show_ratio)&&(this._loadedAt=0),this._config={...t},t.range&&t.range!==i&&ne.includes(t.range)&&(this._range=t.range,this._loadedAt=0)}getCardSize(){return 12}getGridOptions(){return{columns:12,min_columns:6,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>this._load(),6e4),this._resize=new ResizeObserver(t=>{const e=Math.floor(t[0].contentRect.width);e&&Math.abs(e-this._width)>4&&(this._width=e)}),this._resize.observe(this)}disconnectedCallback(){var t;super.disconnectedCallback(),window.clearInterval(this._timer),null===(t=this._resize)||void 0===t||t.disconnect()}poolReady(){this._loadedAt=0,this._load()}extraEntities(){return[]}shouldUpdate(t){return this.syncDark(),1!==t.size||!t.has("hass")||!this._pool||this.languageChanged()}_show(t){var e;return!1!==(null===(e=this._config)||void 0===e?void 0:e[t])}_setRange(t){t!==this._range&&(this._range=t,this._hover=null,this._loadedAt=0,this._load())}async _load(){const t=this.hass,e=this._pool;if(!t||!e)return;const i=Date.now();if(i-this._loadedAt<se)return;this._loadedAt=i;const a=++this._request,o=this._range,s=re[o],n={start:i-s.length,end:i},r=new Date(n.start),l=new Date(i),d=e.entities,h=e.sources.air_temperature||"",c=[d.ph,d.orp,d.water_temperature,h,...this._show("show_ratio")?[d.acid_response,d.chlorine_response]:[]].filter(Boolean);this._busy=!0;try{const p=s.history?[d.pump_running,d.acid_dosed_today,d.chlorine_dosed_today,...s.lines?[]:c]:[],u=new Date(i);u.setHours(24,0,0,0);const _="hour"===s.bars?Math.ceil(i/ae)*ae:u.getTime(),m={start:_-s.length,end:_},g={start:u.getTime()-s.filtrationLength,end:u.getTime()},[f,b,v,w,y,x]=await Promise.all([p.length?xt(t,p,r,l):Promise.resolve({}),s.lines?Mt(t,c,r,l,s.lines,["mean","min","max"]):Promise.resolve({}),s.history?Promise.resolve({}):Mt(t,[d.acid_consumed,d.chlorine_consumed],r,l,s.doses,["change"]),Mt(t,[d.acid_consumed,d.chlorine_consumed],new Date(m.start),l,s.bars,["change"]),Mt(t,[d.filtered_hours_today],new Date(g.start),l,s.filtration,["change","max"]),bt(t,e.entry_id,r,l).catch(()=>null)]);if(a!==this._request)return;const k=f,$=t=>t?s.lines?function(t){var e,i;const a=[];for(const o of t||[])null!==o.mean&&void 0!==o.mean&&a.push({t:(o.start+o.end)/2,v:o.mean,lo:null!==(e=o.min)&&void 0!==e?e:void 0,hi:null!==(i=o.max)&&void 0!==i?i:void 0});return a}(b[t]):At(kt(k[t]),n,288):[],A=(t,e,i)=>{if(x)return function(t,e,i){const a=[];for(const o of t){const t=Date.parse(null==o?void 0:o.started_at),s=Number(null==o?void 0:o.volume_ml);(null==o?void 0:o.product)===e&&Number.isFinite(t)&&Number.isFinite(s)&&(t<i.start||t>i.end||s<=0||a.push({t,v:s,logged:!0,origin:o.origin,response:o.response,target:o.target_ml}))}return a.sort((t,e)=>t.t-e.t)}(x,t,n);const a=s.history?function(t,e=1){const i=[];for(let a=1;a<t.length;a++){const o=t[a].v-t[a-1].v;if(o>=e){const e=i[i.length-1];e&&t[a].t-e.t<6e5?e.v+=o:i.push({t:t[a].t,v:o})}}return i}(kt(k[e])):St(v[i]).filter(t=>t.v>=1);return a.map(t=>({...t,logged:!1}))},M="week"===s.filtration?7:1;this._data={range:o,span:n,ph:$(d.ph),orp:$(d.orp),water:$(d.water_temperature),air:$(h),pump:s.history?$t(k[d.pump_running],i):[],acidDoses:A("acid",d.acid_dosed_today,d.acid_consumed),chlorineDoses:A("chlorine",d.chlorine_dosed_today,d.chlorine_consumed),acidUse:St(w[d.acid_consumed]),chlorineUse:St(w[d.chlorine_consumed]),filtration:(y[d.filtered_hours_today]||[]).map(t=>{var e,i;const a=1===M?null!==(e=t.max)&&void 0!==e?e:t.change:null!==(i=t.change)&&void 0!==i?i:7*t.max;return{t:t.start,v:Math.max(Number(a)||0,0)/M}}),acidRatio:this._show("show_ratio")?$(d.acid_response):[],chlorineRatio:this._show("show_ratio")?$(d.chlorine_response):[],filtrationSpan:g,barSpan:m}}catch{a===this._request&&(this._loadedAt=i-se+3e4)}finally{a===this._request&&(this._busy=!1)}}renderCard(){if(!this._config||!this.hass)return Y``;const t=this._lang;if(!this._pool)return Y`<ha-card>
        <div class="message">
          ${this._failed?Y`<b>${Vt(t,"error")}</b>${Vt(t,"error_hint")}`:Vt(t,"loading")}
        </div>
      </ha-card>`;const e=this._data&&this._data.range===this._range?this._data:void 0,i=this._pool.settings;return Y`<ha-card>
      <div class="header">
        <div class="title">${this._config.title||Vt(t,"charts_title")}</div>
        <div class="ranges ${this._busy?"busy":""}" role="tablist">
          ${ne.map(e=>Y`<button
                role="tab"
                class=${e===this._range?"selected":""}
                aria-selected=${e===this._range}
                @click=${()=>this._setRange(e)}
              >
                ${Vt(t,`range_${e}`)}
              </button>`)}
        </div>
      </div>
      ${e&&this._width?Y`
            ${this._show("show_ph")?this._linePanel(e,Vt(t,"ph"),[{points:e.ph,colour:"var(--pw-acid-text)",label:Vt(t,"ph"),decimals:2,unit:""}],i.ph,e.acidDoses,"acid"):J}
            ${this._show("show_orp")?this._linePanel(e,Vt(t,"orp"),[{points:e.orp,colour:"var(--pw-chlorine-text)",label:Vt(t,"orp"),decimals:0,unit:" mV"}],i.orp,e.chlorineDoses,"chlorine"):J}
            ${this._show("show_temperature")?this._linePanel(e,Vt(t,"temperature"),[{points:e.water,colour:"var(--pw-accent)",label:Vt(t,"water"),decimals:1,unit:" °C"},{points:e.air,colour:"var(--pw-air)",label:Vt(t,"air"),decimals:1,unit:" °C"}]):J}
            ${this._show("show_ratio")?this._ratioPanel(e):J}
            <div class="bars-row">
              ${this._show("show_consumption")?this._consumptionPanel(e):J}
              ${this._show("show_filtration")?this._filtrationPanel(e):J}
            </div>
          `:Y`<div class="message">${Vt(t,"loading")}</div>`}
    </ha-card>`}_timeTicks(t,e,i){const a=this._lang,o=[],s=new Date(t.start),n=Math.max(Math.floor(i/64),2);if("24h"===e){const e=n>=8?3:n>=4?6:12;s.setMinutes(0,0,0),s.setHours(Math.ceil((s.getHours()+.01)/e)*e);for(let i=s.getTime();i<=t.end;i+=e*ae)o.push({t:i,label:`${String(new Date(i).getHours()).padStart(2,"0")}:00`})}else if("7d"===e||"30d"===e){const i="7d"===e?7:30,r=Math.max(Math.ceil(i/n),1);s.setHours(0,0,0,0),s.getTime()<t.start&&s.setDate(s.getDate()+1);for(let i=0;s.getTime()<t.end;i++)i%r===0&&o.push({t:s.getTime(),label:"7d"===e?s.toLocaleDateString(a,{weekday:"short",day:"numeric"}):s.toLocaleDateString(a,{day:"numeric",month:"short"})}),s.setDate(s.getDate()+1)}else{const e=n>=12?1:n>=6?2:3;s.setDate(1),s.setHours(0,0,0,0),s.setMonth(s.getMonth()+1);for(let i=0;s.getTime()<=t.end;i++)i%e===0&&o.push({t:s.getTime(),label:s.toLocaleDateString(a,{month:"short"})}),s.setMonth(s.getMonth()+1)}return o}_formatTime(t,e){const i=this._lang,a=new Date(t);return"1y"===e?a.toLocaleDateString(i,{day:"numeric",month:"short",year:"numeric"}):a.toLocaleString(i,{weekday:"24h"===e?void 0:"short",day:"24h"===e?void 0:"numeric",month:"30d"===e?"short":void 0,hour:"2-digit",minute:"2-digit"})}_pointer(t,e,i){const a=t.currentTarget.getBoundingClientRect(),o=t.clientX-a.left,s=e.width-e.left-e.right,n=Math.min(Math.max((o-e.left)/s,0),1);this._hover=i.start+n*(i.end-i.start)}_linePanel(t,e,i,a,o=[],s){const n=this._lang,r=t.span,l={width:Math.max(this._width-34,200),height:150,left:38,right:8,top:8,bottom:20},{width:d,height:h,left:c,right:p,top:u,bottom:_}=l,m=d-c-p,g=h-u-_,f=i.flatMap(t=>t.points),b=f.length<2;let v=b?0:Math.min(...f.map(t=>{var e;return null!==(e=t.lo)&&void 0!==e?e:t.v})),w=b?1:Math.max(...f.map(t=>{var e;return null!==(e=t.hi)&&void 0!==e?e:t.v}));if(a){const t=.5*(a.band_high-a.band_low);v=Math.min(v,a.band_low-t),w=Math.max(w,a.band_high+t)}[v,w]=ee(v,w,.08,.5);const y=t=>c+(t-r.start)/(r.end-r.start)*m,x=t=>u+g-(t-v)/(w-v)*g,k=ie(v,w,4),$=le(k),A=this._timeTicks(r,t.range,m),M=Math.max(...o.map(t=>t.v),1),S=o.length>40,z=o.length>240?[]:o,P=this._hover,E=null===P?[]:i.map(t=>({series:t,point:Pt(t.points,P)})).filter(t=>null!==t.point),C=null===P?null:Pt(o,P),N=C&&null!==P&&Math.abs(C.t-P)<(r.end-r.start)/60?C:null;return Y`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${e}</span>
        <span class="chart-legend">
          ${i.length>1?i.map(t=>Y`<span><i class="key" style="background:${t.colour}"></i>${t.label}</span>`):J}
          ${a?Y`<span><i class="key band-key"></i>${Vt(n,"ideal_band")}</span>`:J}
          ${s&&z.length?Y`<span><i class="key dose-key ${s} ${z[0].logged?"drop":""}"></i>${Vt(n,"dose")} ${Vt(n,s).toLowerCase()}</span>`:J}
          ${t.pump.length?Y`<span><i class="key pump-key"></i>${Vt(n,"pump_running_band")}</span>`:J}
        </span>
      </div>
      <div class="chart-body">
        <svg
          width=${d}
          height=${h}
          viewBox="0 0 ${d} ${h}"
          @pointermove=${t=>this._pointer(t,l,r)}
          @pointerdown=${t=>this._pointer(t,l,r)}
          @pointerleave=${()=>this._hover=null}
        >
          ${t.pump.map(t=>Q`<rect class="pump-stripe" x=${y(Math.max(t.start,r.start))} y=${u} width=${Math.max(y(t.end)-y(Math.max(t.start,r.start)),.5)} height=${g} />`)}
          ${a?Q`<rect class="ideal" x=${c} y=${x(a.band_high)} width=${m} height=${Math.max(x(a.band_low)-x(a.band_high),0)} rx="3" />
                <line class="target" x1=${c} x2=${c+m} y1=${x(a.setpoint)} y2=${x(a.setpoint)} />`:J}
          ${k.map(t=>Q`<line class="grid-line" x1=${c} x2=${c+m} y1=${x(t)} y2=${x(t)} />
                <text class="axis y" x=${c-6} y=${x(t)+3.5} text-anchor="end">${Gt(n,t,$)}</text>`)}
          ${A.map(t=>Q`<line class="grid-line x" x1=${y(t.t)} x2=${y(t.t)} y1=${u} y2=${u+g} />
                <text class="axis" x=${y(t.t)} y=${h-5} text-anchor="middle">${t.label}</text>`)}
          ${z.map(t=>{if(t.logged)return J;const e=(S?3:4)+(S?3:6)*Math.sqrt(t.v/M),i=y(t.t),a=u+g;return Q`<path class="dose-mark ${null!=s?s:""}" d="M${i-e/2} ${a} L${i} ${a-e} L${i+e/2} ${a} Z" />
              ${S?J:Q`<line class="dose-line ${null!=s?s:""}" x1=${i} x2=${i} y1=${u} y2=${a-e} />`}`})}
          ${i.map(e=>{const i=(e=>{const i=e.filter(t=>void 0!==t.lo&&void 0!==t.hi);if(i.length<2||"24h"===t.range)return"";const a=i.map((t,e)=>`${e?"L":"M"}${y(t.t).toFixed(1)} ${x(t.hi).toFixed(1)}`),o=i.slice().reverse().map(t=>`L${y(t.t).toFixed(1)} ${x(t.lo).toFixed(1)}`);return`${a.join(" ")} ${o.join(" ")} Z`})(e.points);return Q`${i?Q`<path class="envelope" d=${i} fill=${e.colour} />`:J}
              <path class="line" d=${(t=>{let e="",i=0;const a=Math.max((r.end-r.start)/40,72e5);for(const o of t)e+=`${e&&o.t-i<a?"L":"M"}${y(o.t).toFixed(1)} ${x(o.v).toFixed(1)} `,i=o.t;return e})(e.points)} stroke=${e.colour} />`})}
          ${z.map(t=>{var e,a,o,n,r;if(!t.logged)return J;const l=null!==(o=zt(null!==(a=null===(e=i[0])||void 0===e?void 0:e.points)&&void 0!==a?a:[],t.t))&&void 0!==o?o:Pt(null!==(r=null===(n=i[0])||void 0===n?void 0:n.points)&&void 0!==r?r:[],t.t);if(!l)return J;const d=(S?3:4)+(S?2:4)*Math.sqrt(t.v/M),h=y(t.t),c=Math.min(Math.max(x(l.v),u+2*d),u+g);return Q`<path class="dose-drop ${null!=s?s:""} ${"external"===t.origin||"manual_log"===t.origin?"outside":""}"
              d="M${h.toFixed(1)} ${(c-2.2*d).toFixed(1)} C${(h+d).toFixed(1)} ${(c-d).toFixed(1)} ${(h+d).toFixed(1)} ${(c-.2*d).toFixed(1)} ${h.toFixed(1)} ${(c-.2*d).toFixed(1)} C${(h-d).toFixed(1)} ${(c-.2*d).toFixed(1)} ${(h-d).toFixed(1)} ${(c-d).toFixed(1)} ${h.toFixed(1)} ${(c-2.2*d).toFixed(1)} Z" />`})}
          ${b?Q`<text class="axis" x=${c+m/2} y=${u+g/2} text-anchor="middle">${Vt(n,"no_data")}</text>`:J}
          ${null!==P?Q`<line class="cross" x1=${y(P)} x2=${y(P)} y1=${u} y2=${u+g} />
                ${E.map(t=>Q`<circle class="cross-dot" cx=${y(t.point.t)} cy=${x(t.point.v)} r="4" stroke=${t.series.colour} />`)}`:J}
        </svg>
        ${null!==P&&E.length?Y`<div class="tip ${y(P)>d/2?"left":""}" style="left:${y(P)}px">
              <b>${this._formatTime(P,t.range)}</b>
              ${E.map(t=>Y`<span><i class="key" style="background:${t.series.colour}"></i>${t.series.label}
                    ${Gt(n,t.point.v,t.series.decimals)}${t.series.unit}</span>`)}
              ${N&&s?this._doseTip(N,s):J}
            </div>`:J}
      </div>
    </div>`}_ratioLegend(t){var e,i;const a=this._lang,o=null!==(i=null===(e=this.entity(`${t}_response`))||void 0===e?void 0:e.attributes)&&void 0!==i?i:{},s="acid"===t?"ml_per_tenth":"ml_per_10mv",n=t=>"number"==typeof t&&Number.isFinite(t)?Gt(a,t,t<10?1:0):null,r=n(o[s]),l=n(o[`configured_${s}`]),d=o.confidence,h=[null!==r?`${Vt(a,t)} ${Vt(a,"acid"===t?"ratio_acid":"ratio_chlorine",{amount:r})}`:Vt(a,t)];return null!==l&&h.push(Vt(a,"ratio_configured",{amount:l})),"low"!==d&&"medium"!==d&&"high"!==d||h.push(Vt(a,`confidence_${d}`).toLowerCase()),h.join(" · ")}_ratioPanel(t){const e=this._lang,i=t.span,a=null===re[t.range].lines,o=[{product:"acid",points:t.acidRatio,colour:"var(--pw-acid-text)",unit:"pH/100 mL"},{product:"chlorine",points:t.chlorineRatio,colour:"var(--pw-chlorine-text)",unit:"mV/100 mL"}].filter(t=>t.points.length>0).map(t=>{var e;const i=Math.min(...t.points.map(t=>t.v)),a=Math.max(...t.points.map(t=>t.v)),[o,s]=ee(i,a,.2,.1*Math.abs(a)||.5),n=ie(o,s,3),r=n.length>1?Math.abs(n[1]-n[0]):Math.abs(s)||1,l=Math.min(Math.max(Math.ceil(-Math.log10(r)-1e-9),0),5),d=null===(e=this.entity(`${t.product}_response`))||void 0===e?void 0:e.attributes.unit_of_measurement;return{...t,lo:o,hi:s,ticks:n,decimals:l,unit:"string"==typeof d&&d?d:t.unit}});if(!o.length)return J;const s={width:Math.max(this._width-34,200),height:130,left:44,right:o.length>1?40:8,top:8,bottom:20},{width:n,height:r,left:l,right:d,top:h,bottom:c}=s,p=n-l-d,u=r-h-c,_=t=>l+Math.min(Math.max((t-i.start)/(i.end-i.start),0),1)*p,m=this._timeTicks(i,t.range,p),g=this._hover,f=o.map((t,e)=>{var o;const s=e=>h+u-(e-t.lo)/(t.hi-t.lo)*u;let n="";t.points.forEach((t,e)=>{const i=_(t.t).toFixed(1),o=s(t.v).toFixed(1);n+=e?a?`H${i} V${o} `:`L${i} ${o} `:`M${i} ${o} `});const r=t.points[t.points.length-1],l=_(a?i.end:r.t);a&&(n+=`H${l.toFixed(1)}`);const d=null===g?null:a?null!==(o=zt(t.points,g))&&void 0!==o?o:t.points[0]:Pt(t.points,g);return{...t,y:s,d:n,endX:l,endY:s(r.v),at:d,right:e>0}});return Y`<div class="panel chart ratio">
      <div class="chart-head">
        <span class="label">${Vt(e,"ratio")}</span>
        <span class="chart-legend">
          ${f.map(t=>Y`<span class="ratio-legend ${t.product}"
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
          ${f.map(t=>t.ticks.map(i=>Q`${t.right?J:Q`<line class="grid-line" x1=${l} x2=${l+p} y1=${t.y(i)} y2=${t.y(i)} />`}
                  <text class="axis y" style="fill:${t.colour}" x=${t.right?l+p+6:l-6} y=${t.y(i)+3.5} text-anchor=${t.right?"start":"end"}>${Gt(e,i,t.decimals)}</text>`))}
          ${m.map(t=>Q`<line class="grid-line x" x1=${_(t.t)} x2=${_(t.t)} y1=${h} y2=${h+u} />
                <text class="axis" x=${_(t.t)} y=${r-5} text-anchor="middle">${t.label}</text>`)}
          ${f.map(t=>Q`<path class="line ratio-line ${t.product}" d=${t.d} stroke=${t.colour} />
                <circle class="ratio-end" cx=${t.endX} cy=${t.endY} r="3" fill=${t.colour} />`)}
          ${null!==g?Q`<line class="cross" x1=${_(g)} x2=${_(g)} y1=${h} y2=${h+u} />
                ${f.map(t=>t.at?Q`<circle class="cross-dot" cx=${_(a?g:t.at.t)} cy=${t.y(t.at.v)} r="4" stroke=${t.colour} />`:J)}`:J}
        </svg>
        ${null!==g?Y`<div class="tip ${_(g)>n/2?"left":""}" style="left:${_(g)}px">
              <b>${this._formatTime(g,t.range)}</b>
              ${f.map(t=>t.at?Y`<span><i class="key" style="background:${t.colour}"></i>${Vt(e,t.product)}
                      ${Gt(e,t.at.v,t.decimals)} ${t.unit}</span>`:J)}
            </div>`:J}
      </div>
    </div>`}_doseTip(t,e){const i=this._lang,a=[`${Vt(i,"dose")} ${Gt(i,t.v,0)} mL`];if(t.origin){const e=`origin_${t.origin}`,o=Vt(i,e);a.push(o===e?t.origin:o)}if("number"==typeof t.response&&Number.isFinite(t.response)){const o=t.response>0?"+":t.response<0?"−":"±";a.push("acid"===e?`${o}${Gt(i,Math.abs(t.response),2)} pH`:`${o}${Gt(i,Math.abs(t.response),0)} mV`)}return Y`<span><i class="key dose-key ${e} ${t.logged?"drop":""}"></i>${a.join(" · ")}</span>`}_barsPanel(t,e,i,a,o,s,n,r,l=!1){const d=this._lang,h=Math.max(this._width-34,200),c=this._width>=560,p=r&&c?Math.floor((h-12)/2)-26:h,u=130,_=38,m=p-_-8,g=102,f=o.flatMap(t=>t.points),b=1.12*Math.max(...f.map(t=>t.v),0),v=Number.isFinite(b)&&b>0?b:1,w=t=>_+(t-e.start)/(e.end-e.start)*m,y=t=>110-t/v*g,x=ie(0,v,3),k=le(x),$=Math.max(i/(e.end-e.start)*m,2),A=Math.max(.72*$/o.length,1),M=this._timeTicks(e,a,m);return Y`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${t}</span>
        <span class="chart-legend">
          ${o.map(t=>Y`<span><i class="key" style="background:${t.colour}"></i>${t.label}
                <b>${this._amount((t=>{const e=t.reduce((t,e)=>t+e.v,0);return l?t.length?e/t.length:0:e})(t.points),n,s)}</b></span>`)}
        </span>
      </div>
      <div class="chart-body">
        <svg width=${p} height=${u} viewBox="0 0 ${p} ${u}">
          ${x.map(t=>Q`<line class="grid-line" x1=${_} x2=${_+m} y1=${y(t)} y2=${y(t)} />
                <text class="axis y" x=${32} y=${y(t)+3.5} text-anchor="end">${Gt(d,t,k)}</text>`)}
          ${M.map(t=>Q`<text class="axis" x=${w(t.t)+(i===oe?$/2:0)} y=${125} text-anchor="middle">${t.label}</text>`)}
          ${o.map((t,o)=>t.points.filter(t=>t.v>0&&t.t+i>e.start).map(e=>{const i=w(e.t)+.14*$+o*A;return i<37||i>_+m-1?J:Q`<rect class="bar" x=${i} y=${y(e.v)} width=${Math.max(A-1,1)} height=${Math.max(110-y(e.v),1)} rx=${Math.min(A/3,3)} fill=${t.colour}>
                  <title>${this._formatTime(e.t,"24h"===a?"24h":"1y")}: ${Gt(d,e.v,n)}${s}</title>
                </rect>`}))}
          ${f.every(t=>t.v<=0)?Q`<text class="axis" x=${_+m/2} y=${59} text-anchor="middle">${Vt(d,"no_data")}</text>`:J}
        </svg>
      </div>
    </div>`}_amount(t,e,i){return" mL"===i&&t>=1e4?`${Gt(this._lang,t/1e3,1)} L`:`${Gt(this._lang,t,e)}${i}`}_consumptionPanel(t){const e=this._lang,i=re[t.range];return this._barsPanel(Vt(e,"consumption"),t.barSpan,i.barMs,t.range,[{points:t.acidUse,colour:"var(--pw-acid)",label:Vt(e,"acid")},{points:t.chlorineUse,colour:"var(--pw-chlorine)",label:Vt(e,"chlorine")}]," mL",0,this._show("show_filtration"))}_filtrationPanel(t){const e=this._lang,i=re[t.range];return this._barsPanel(Vt(e,"filtration_hours"),t.filtrationSpan,"week"===i.filtration?7*oe:oe,"24h"===t.range?"7d":t.range,[{points:t.filtration,colour:"var(--pw-accent)",label:Vt(e,"average")}]," h",1,this._show("show_consumption"),!0)}}de.properties={...Yt.properties,_range:{state:!0},_data:{state:!0},_hover:{state:!0},_width:{state:!0},_busy:{state:!0}},de.styles=[te,p`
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
      ${Qt("(min-width: 560px)","pw-wide",[[".bars-row","grid-template-columns:repeat(auto-fit, minmax(0, 1fr))"]])}
      .bars-row .chart:last-child,
      .bars-row .chart {
        margin-bottom: 0;
      }
      ${Qt("(max-width: 559px)","pw-narrow",[[".bars-row .chart:first-child:not(:last-child)","margin-bottom:12px"]])}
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
      ${Zt([[".chart-legend > span","right",12],[".chart-legend span > *:first-child","right",5],[".tip span > *:first-child","right",5],[".tip > * + *","top",2]])}
    `];const he=["show_pool","show_gauges","show_sparklines","show_timeline","show_bottles","show_probes","show_tasks","show_care","show_cost","show_explanation","show_pump_button"],ce=["off","simple","full"],pe=["auto","always","off"],ue=["auto","full","light","off"],_e=["show_ph","show_orp","show_temperature","show_consumption","show_filtration","show_ratio"],me=["24h","7d","30d","1y"],ge=["auto","es","en"];class fe extends mt{constructor(){super(...arguments),this._config={},this._asked=!1,this.withDosing=!1}setConfig(t){this._config={...t}}willUpdate(){var t;this.hass&&!this._asked&&(this._asked=!0,(t=this.hass,t.callWS({type:"poolwise/entries"})).then(t=>this._entries=t).catch(()=>this._entries=[]))}_set(t,e){const i={...this._config};""===e||null==e?delete i[t]:i[t]=e,"language"===t&&"auto"===e&&delete i[t],t.startsWith("show_")&&!0===e&&delete i[t],"dosing_animation"===t&&"simple"===e&&delete i[t],"force_animation"===t&&!1===e&&delete i[t],"background_effects"===t&&"auto"===e&&delete i[t],this._config=i,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:i},bubbles:!0,composed:!0}))}get _lang(){return It(this.hass,this._config.language)}_entrySelector(){const t=this.hass,e=this._lang,i=Vt(e,"ed_entry");if(customElements.get("ha-selector"))return Y`<ha-selector
        .hass=${t}
        .selector=${{config_entry:{integration:"poolwise"}}}
        .value=${this._config.entry_id}
        .label=${i}
        .required=${!1}
        @value-changed=${t=>{t.stopPropagation(),this._set("entry_id",t.detail.value)}}
      ></ha-selector>`;const a=this._entries||[];return Y`<label class="field">
      <span>${i}</span>
      <select
        @change=${t=>this._set("entry_id",t.target.value)}
      >
        <option value="" ?selected=${!this._config.entry_id}>
          ${1===a.length?`${a[0].title} ${Vt(e,"ed_only_entry")}`:"—"}
        </option>
        ${a.map(t=>Y`<option value=${t.entry_id} ?selected=${t.entry_id===this._config.entry_id}>
              ${t.title}
            </option>`)}
      </select>
    </label>`}render(){if(!this.hass)return Y``;const t=this._lang,e=this._config;return Y`<div class="form">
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
          ${ge.map(i=>Y`<option
                value=${i}
                ?selected=${(ge.includes(e.language)?e.language:"auto")===i}
              >
                ${Vt(t,`ed_language_${i}`)}
              </option>`)}
        </select>
      </label>
      ${this.withRange?Y`<label class="field">
            <span>${Vt(t,"ed_range")}</span>
            <select @change=${t=>this._set("range",t.target.value)}>
              ${me.map(i=>Y`<option value=${i} ?selected=${(e.range||"24h")===i}>
                    ${Vt(t,`range_${i}`)}
                  </option>`)}
            </select>
          </label>`:J}
      ${this.withDosing?Y`<label class="field">
              <span>${Vt(t,"ed_show_weather")}</span>
              <select
                @change=${t=>this._set("show_weather",t.target.value)}
              >
                ${pe.map(i=>Y`<option
                      value=${i}
                      ?selected=${(!1===e.show_weather||"off"===e.show_weather?"off":"always"===e.show_weather?"always":"auto")===i}
                    >
                      ${Vt(t,`ed_weather_${i}`)}
                    </option>`)}
              </select>
            </label>
            <label class="field">
              <span>${Vt(t,"ed_dosing_animation")}</span>
              <select
                @change=${t=>this._set("dosing_animation",t.target.value)}
              >
                ${ce.map(i=>Y`<option
                      value=${i}
                      ?selected=${(ce.includes(e.dosing_animation)?e.dosing_animation:"simple")===i}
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
            </label>`:J}
      <label class="field">
        <span>${Vt(t,"ed_background_effects")}</span>
        <select
          @change=${t=>this._set("background_effects",t.target.value)}
        >
          ${ue.map(i=>Y`<option
                value=${i}
                ?selected=${(ue.includes(e.background_effects)?e.background_effects:"auto")===i}
              >
                ${Vt(t,`ed_effects_${i}`)}
              </option>`)}
        </select>
      </label>
      <fieldset>
        <legend>${Vt(t,"ed_sections")}</legend>
        ${this.sections.map(i=>Y`<label class="check">
              <input
                type="checkbox"
                .checked=${!1!==e[i]}
                @change=${t=>this._set(i,t.target.checked)}
              />
              <span>${Vt(t,`ed_${i}`)}</span>
            </label>`)}
      </fieldset>
    </div>`}}fe.properties={hass:{attribute:!1},_config:{state:!0},_entries:{state:!0}},fe.styles=p`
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
  `;const be=[.75,1.3],ve=Math.PI/180;function we(t,e,i){return Math.min(i,Math.max(e,t))}class ye{constructor(){this.width=1,this.height=1,this.vw=1,this.ratio=1,this.base=0,this.fine=0,this.zoom=1,this.cx=.5,this.cy=.5}get vh(){return this.vw*this.ratio}get angle(){return this.base+this.fine}get zoomed(){return this.zoom>1.001}get whole(){return!this.zoomed&&Math.abs((this.angle%360+360)%360)<.01}_box(t){const e=Math.abs(Math.cos(t*ve)),i=Math.abs(Math.sin(t*ve));return[this.width*e+this.height*i,this.width*i+this.height*e]}fitScale(){const[t,e]=this._box(this.angle);return Math.min(this.vw/t,this.vh/e)}scale(){return this.fitScale()*this.zoom}toScreen(t){const e=this.scale(),i=Math.cos(this.angle*ve),a=Math.sin(this.angle*ve),o=(t[0]-this.cx)*this.width*e,s=(t[1]-this.cy)*this.height*e;return[this.vw/2+o*i-s*a,this.vh/2+o*a+s*i]}toPhoto(t,e){const i=this.scale(),a=Math.cos(this.angle*ve),o=Math.sin(this.angle*ve),s=(t-this.vw/2)/i,n=(e-this.vh/2)/i;return[this.cx+(s*a+n*o)/this.width,this.cy+(-s*o+n*a)/this.height]}transform(){const[t,e]=this.toScreen([0,0]),i=Math.cos(this.angle*ve),a=Math.sin(this.angle*ve),o=t=>Number(t.toFixed(6));return`matrix(${o(i)},${o(a)},${o(-a)},${o(i)},${o(t)},${o(e)})`}_settle(){this.zoom=we(this.zoom,1,8),this.zoomed?(this.cx=we(this.cx,0,1),this.cy=we(this.cy,0,1)):(this.cx=.5,this.cy=.5)}zoomAt(t,e=this.vw/2,i=this.vh/2){const a=this.toPhoto(e,i);this.zoom=we(this.zoom*t,1,8);const o=this.toPhoto(e,i);this.cx+=a[0]-o[0],this.cy+=a[1]-o[1],this._settle()}panBy(t,e){if(!this.zoomed)return;const i=this.toPhoto(0,0),a=this.toPhoto(t,e);this.cx-=a[0]-i[0],this.cy-=a[1]-i[1],this._settle()}_wholeRatio(){const[t,e]=this._box(this.base);return we(e/t,.5,1.4)}quarter(){this.base=(this.base+90)%360,this.ratio=this._wholeRatio(),this._settle()}turn(t){this.fine=we(t,-45,45),this._settle()}fit(){this.zoom=1,this.ratio=this._wholeRatio(),this._settle()}reset(){this.base=0,this.fine=0,this.fit()}frame(t,e,i){if(!t.length)return;this.base=(e%360+360)%360,this.fine=0;const a=Math.cos(this.base*ve),o=Math.sin(this.base*ve);let s=1/0,n=-1/0,r=1/0,l=-1/0;for(const[e,i]of t){const t=e*this.width,d=i*this.height,h=t*a-d*o,c=t*o+d*a;s=Math.min(s,h),n=Math.max(n,h),r=Math.min(r,c),l=Math.max(l,c)}const d=n-s+2*i,h=l-r+2*i;this.ratio=we(h/d,be[0],be[1]);const c=(s+n)/2,p=(r+l)/2;this.cx=(c*a+p*o)/this.width,this.cy=(-c*o+p*a)/this.height,this.zoom=1;const u=Math.min(this.vw/d,this.vh/h);this.zoom=we(u/this.fitScale(),1,8),this._settle()}}const xe=["free_chlorine","ph"],ke=1.5,$e=112,Ae={free_chlorine:[0,50],ph:[0,14]};function Me(t){return new Promise((e,i)=>{const a=new Image;a.onload=()=>e(a),a.onerror=()=>i(new Error("not an image")),a.src=t})}function Se(t){return new Promise(e=>{const i=new FileReader;i.onload=()=>e(new Uint8Array(i.result)),i.onerror=()=>e(new Uint8Array(0)),i.readAsArrayBuffer(t.slice(0,262144))})}let ze;async function Pe(t){const e=URL.createObjectURL(t);try{const[i,a,o]=await Promise.all([Me(e),Se(t),(null!=ze||(ze=Me("data:image/jpeg;base64,/9j/4QAiRXhpZgAASUkqAAgAAAABABIBAwABAAAABgAAAAAAAAD/2wBDACgcHiMeGSgjISMtKygwPGRBPDc3PHtYXUlkkYCZlo+AjIqgtObDoKrarYqMyP/L2u71////m8H////6/+b9//j/2wBDASstLTw1PHZBQXb4pYyl+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj/wAARCAABAAIDASIAAhEBAxEB/8QAFAABAAAAAAAAAAAAAAAAAAAAAP/EABQQAQAAAAAAAAAAAAAAAAAAAAD/xAAUAQEAAAAAAAAAAAAAAAAAAAAA/8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAwDAQACEQMRAD8AAA//2Q==").then(t=>1===t.naturalWidth&&2===t.naturalHeight,()=>!1)),ze)]),s=i.naturalWidth,n=i.naturalHeight;if(!s||!n)throw new Error("not an image");const r=o?1:function(t){const e=new DataView(t.buffer,t.byteOffset,t.byteLength),i=e.byteLength;if(i<4||65496!==e.getUint16(0))return 1;let a=2;for(;a+4<=i;){if(255!==e.getUint8(a))return 1;const t=e.getUint8(a+1);if(218===t||217===t)return 1;const o=e.getUint16(a+2);if(o<2)return 1;const s=a+4;if(225===t&&s+14<=i&&1165519206===e.getUint32(s)&&0===e.getUint16(s+4)){const t=s+6,a=e.getUint16(t);if(18761!==a&&19789!==a)return 1;const o=18761===a,n=t+e.getUint32(t+4,o);if(n+2>i)return 1;const r=e.getUint16(n,o);for(let t=0;t<r;t+=1){const a=n+2+12*t;if(a+12>i)return 1;if(274===e.getUint16(a,o)){const t=e.getUint16(a+8,o);return t>=1&&t<=8?t:1}}return 1}a=s+o-2}return 1}(a),l=r>=5;return{image:i,url:e,orientation:r,width:l?n:s,height:l?s:n}}catch(t){throw URL.revokeObjectURL(e),t}}function Ee(t,e=null){const[i,a,o,s]=null!=e?e:[0,0,1,1],n=(o-i)*t.width,r=(s-a)*t.height,l=Math.min(1,1600/Math.max(n,r)),d=document.createElement("canvas");d.width=Math.max(1,Math.round(n*l)),d.height=Math.max(1,Math.round(r*l));const h=d.getContext("2d");if(!h)throw new Error("no canvas");const c=d.width/(o-i),p=d.height/(s-a),u=t.orientation>=5,_=u?p:c,m=u?c:p,g={2:[-1,0,0,1,_,0],3:[-1,0,0,-1,_,m],4:[1,0,0,-1,0,m],5:[0,1,1,0,0,0],6:[0,1,-1,0,m,0],7:[0,-1,-1,0,m,_],8:[0,-1,1,0,0,_]};h.translate(-i*c,-a*p);const f=g[t.orientation];f&&h.transform(...f),h.drawImage(t.image,0,0,_,m);let b=d.toDataURL("image/jpeg",.92);for(const t of[.8,.6,.4]){if(b.length<=3e6)break;b=d.toDataURL("image/jpeg",t)}return b}class Ce extends mt{constructor(){super(...arguments),this.language="en",this.mode="photo",this.task=!1,this._stage="tips",this._values={},this._confirm=!1,this._logged={},this._notes=[],this._taskClosed=!1,this._image="",this._photo=null,this._source=null,this._points={},this._active=0,this._result=null,this._error=null,this._busy=!1,this._reviewed=!1,this._locating=!1,this._cropped=!1,this._touched=new Set,this._view=new ye,this._framed=!1,this._observer=null,this._observed=null,this._pointers=new Map,this._pinch=0,this._moved=!1,this._drag=null,this._loupe=null,this._tap=null,this._resized=()=>this._measure(),this._dragMove=t=>{const e=this._drag;if(!e||t.pointerId!==e.pointer)return;const[i,a]=this._at(t),[o,s]=this._view.toScreen(this._points[e.key]);!e.moved&&Math.hypot(i-e.dx-o,a-e.dy-s)<4||(e.moved=!0,t.preventDefault(),this._points={...this._points,[e.key]:this._fraction(i-e.dx,a-e.dy)},this._touched.add(e.key),this._loupe=[i,a])},this._dragEnd=t=>{const e=this._drag;e&&t.pointerId===e.pointer&&(this._endDrag(),this._moved=e.moved,e.moved&&setTimeout(()=>this._moved=!1,0))},this._touchMove={handleEvent:t=>{(this._drag||this._view.zoomed||t.touches.length>1)&&t.cancelable&&t.preventDefault()},passive:!1}}disconnectedCallback(){super.disconnectedCallback(),this._endDrag(),this._observer&&this._observer.disconnect(),this._observer=null,this._observed=null,window.removeEventListener("resize",this._resized),this._discard()}connectedCallback(){super.connectedCallback(),window.addEventListener("resize",this._resized)}willUpdate(t){t.has("mode")&&(this._discard(),this._result=null,this._error=null,this._confirm=!1,this._values={},this._stage="manual"===this.mode?"manual":"tips")}updated(){var t;const e=this.renderRoot.querySelector(".photo");e!==this._observed&&(this._observer&&this._observer.disconnect(),this._observed=e,e&&"undefined"!=typeof ResizeObserver&&(this._observer=null!==(t=this._observer)&&void 0!==t?t:new ResizeObserver(()=>this._measure()),this._observer.observe(e))),this._measure()}_measure(){const t=this._observed;if(!t)return;const e=t.clientWidth;e<=0||Math.abs(e-this._view.vw)<.5||(this._view.vw=e,this._framed&&this._frameKit(),this.requestUpdate())}get unsaved(){return"result"===this._stage}_t(t,e={}){return Vt(this.language,t,e)}_marks(){var t,e;const i=[];for(const a of null!==(e=null===(t=this._photo)||void 0===t?void 0:t.profile.tubes)&&void 0!==e?e:[]){const t=a.scale.length-1;i.push({tube:a.key,strip:-1}),i.push({tube:a.key,strip:0,value:a.scale[0]}),i.push({tube:a.key,strip:t,value:a.scale[t]});for(let e=1;e<t;e++)i.push({tube:a.key,strip:e,value:a.scale[e]})}return i}_key(t){return`${t.tube}:${t.strip}`}_tubeName(t){return xe.includes(t)?this._t(`kit_${t}`):t}_markName(t){const e=this._tubeName(t.tube);return t.strip<0?this._t("kit_tube",{name:e}):this._t("kit_strip",{name:e,value:Gt(this.language,t.value,1)})}async _picked(t){var e;const i=t.target,a=i.files&&i.files[0];if(i.value="",a&&this.hass){this._discard(),this._error=null,this._result=null,this._stage="uploading";try{const t=await Pe(a);this._source=t;let i=Ee(t),o=await this.hass.callWS({type:"poolwise/kit_photo/upload",entry_id:this.entryId,image:i}),s=!1;const n=this._cutOutFor(t,o);if(n)try{const a=Ee(t,n),r=await this.hass.callWS({type:"poolwise/kit_photo/upload",entry_id:this.entryId,image:a,frame:n,replaces:o.photo_id});if(!r.located||"low"===r.located.confidence||!r.positions){const t=r.width/((n[2]-n[0])*o.width);r.positions=this._intoFrame(o.positions,n),r.source=o.source,r.located={...o.located,strip_px:(null!==(e=o.located.strip_px)&&void 0!==e?e:0)*t}}o=r,i=a,s=!0}catch{}this._image=i,this._cropped=s,this._adopt(o),this._stage="marking"}catch(t){this._fail(t),this._stage="tips"}}}_cutOutFor(t,e){const i=e.located;if(!i||"low"===i.confidence||!e.positions)return null;const a=i.strip_px;if(null===a||a<=0||a>=24)return null;if(t.width<1.25*e.width)return null;const o=[];for(const t of Object.values(e.positions))o.push(t.tube,...t.strips);const s=3*a,n=function(t,e,i){const a=t.map(t=>t[0]),o=t.map(t=>t[1]),s=t=>Number(Math.min(1,Math.max(0,t)).toFixed(4));return[s(Math.min(...a)-e),s(Math.min(...o)-i),s(Math.max(...a)+e),s(Math.max(...o)+i)]}(o,s/e.width,s/e.height);return n[2]-n[0]>.01&&n[3]-n[1]>.01?n:null}_intoFrame(t,e){const[i,a,o,s]=e,n=t=>[Number(((t[0]-i)/(o-i)).toFixed(4)),Number(((t[1]-a)/(s-a)).toFixed(4))],r={};for(const[e,i]of Object.entries(t))r[e]={tube:n(i.tube),strips:i.strips.map(n)};return r}_adopt(t){if(this._photo=t,this._points={},this._touched=new Set,this._reviewed=!1,t.positions)for(const[e,i]of Object.entries(t.positions))this._points[`${e}:-1`]=i.tube,i.strips.forEach((t,i)=>{this._points[`${e}:${i}`]=t});this._active=this._nextMissing(0);const e=this._view;e.width=t.width,e.height=t.height,e.reset(),this._framed="located"===t.source&&0===this._missing(),this._framed&&this._frameKit()}_needsReview(){var t;return"template"===(null===(t=this._photo)||void 0===t?void 0:t.source)&&!this._reviewed}async _locate(t=!1){const e=this._photo;if(e&&this.hass&&!this._locating){this._locating=!0,this._error=null;try{const i=await this.hass.callWS({type:"poolwise/kit_photo/locate",entry_id:this.entryId,photo_id:e.photo_id,...t?{reset_geometry:!0}:{}});"located"===i.source&&i.positions?this._adopt(i):this._photo={...e,located:i.located,geometry:i.geometry}}catch(t){this._fail(t),"kit_error_expired"===this._error&&(this._photo=null,this._image="",this._stage="tips")}finally{this._locating=!1}}}_fail(t){const e=null==t?void 0:t.code;this._error="kit_photo_not_found"===e?"kit_error_expired":"kit_photo_invalid"===e||t instanceof Error&&"not an image"===t.message?"kit_error_invalid":"kit_error"}_discard(){const t=this._photo;this._photo=null,this._image="",this._cropped=!1,this._loupe=null,this._source&&URL.revokeObjectURL(this._source.url),this._source=null,t&&this.hass&&Promise.resolve(this.hass.callWS({type:"poolwise/kit_photo/discard",entry_id:this.entryId,photo_id:t.photo_id})).catch(()=>{})}_close(){const t=this.unsaved;this._discard(),this._stage="manual"===this.mode?"manual":"tips",this._result=null,this._error=null,this._confirm=!1,this._values={},this.dispatchEvent(new CustomEvent("kit-closed",{bubbles:!0,composed:!0,detail:{unsaved:t}}))}_text(t){return String(Number(t.toFixed(2))).replace(".","es"===this.language?",":".")}_fill(t){const e={};for(const i of xe){const a=t?t[i]:null;e[i]="number"==typeof a?String(a).replace(".","es"===this.language?",":"."):""}this._values=e,this._confirm=!1}_entered(){var t;const e={};for(const i of xe){const a=(null!==(t=this._values[i])&&void 0!==t?t:"").trim().replace(",",".");if(!a)continue;const o=Number(a),[s,n]=Ae[i];if(!Number.isFinite(o)||o<s||o>n)return null;e[i]=o}return Object.keys(e).length?e:null}_nextMissing(t){return this._nextMissingIn(this._points,t)}_nextMissingIn(t,e){const i=this._marks();for(let a=0;a<i.length;a++){const o=(e+a)%i.length;if(!t[this._key(i[o])])return o}return-1}_missing(){return this._marks().filter(t=>!this._points[this._key(t)]).length}_at(t){const e=this.renderRoot.querySelector(".photo"),i=e?e.getBoundingClientRect():{left:0,top:0,width:0};return i.width>0&&Math.abs(i.width-this._view.vw)>=.5&&this._measure(),[t.clientX-i.left,t.clientY-i.top]}_fraction(t,e){const i=this._view.toPhoto(t,e),a=t=>Number(Math.min(1,Math.max(0,t)).toFixed(4));return[a(i[0]),a(i[1])]}_place(t){var e;if(this._moved)return void(this._moved=!1);const[i,a]=this._at(t),o=Date.now(),s=this._tap;if(s&&o-s.time<320&&Math.hypot(i-s.x,a-s.y)<28)return this._points=s.points,this._active=s.active,this._tap=null,this._framed=!1,this._view.zoom<4?this._view.zoomAt(2.5,i,a):this._view.fit(),void this.requestUpdate();this._tap={time:o,x:i,y:a,points:this._points,active:this._active};const n=this._marks()[this._active];if(!n)return;const r=this._view.toPhoto(i,a);if(r[0]<-.01||r[0]>1.01||r[1]<-.01||r[1]>1.01)return;const l=this._fraction(i,a),d={...this._points,[this._key(n)]:l};this._touched.add(this._key(n));const h=null===(e=this._photo)||void 0===e?void 0:e.profile.tubes.find(t=>t.key===n.tube);if(h&&n.strip>=0){const t=h.scale.length-1,e=d[`${n.tube}:0`],i=d[`${n.tube}:${t}`];if(e&&i)for(let a=1;a<t;a++){const o=`${n.tube}:${a}`;if(d[o])continue;const s=a/t;d[o]=[Number((e[0]+s*(i[0]-e[0])).toFixed(4)),Number((e[1]+s*(i[1]-e[1])).toFixed(4))]}}this._points=d,this._active=this._nextMissingIn(d,this._active+1)}_grab(t,e){if("marking"!==this._stage||this._drag)return;if("mouse"===t.pointerType&&0!==t.button)return;const i=this._marks()[e],a=i&&this._points[this._key(i)];if(!a)return;t.stopPropagation();const[o,s]=this._at(t),[n,r]=this._view.toScreen(a);this._drag={key:this._key(i),pointer:t.pointerId,dx:o-n,dy:s-r,moved:!1},this._active=e,window.addEventListener("pointermove",this._dragMove),window.addEventListener("pointerup",this._dragEnd),window.addEventListener("pointercancel",this._dragEnd)}_endDrag(){this._drag=null,this._loupe=null,window.removeEventListener("pointermove",this._dragMove),window.removeEventListener("pointerup",this._dragEnd),window.removeEventListener("pointercancel",this._dragEnd)}_markKey(t,e){const i={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[t.key],a=this._marks()[e],o=a&&this._points[this._key(a)];if(!i||!o||"marking"!==this._stage)return;t.preventDefault(),t.stopPropagation();const s=t.shiftKey?10:1,[n,r]=this._view.toScreen(o);this._points={...this._points,[this._key(a)]:this._fraction(n+i[0]*s,r+i[1]*s)},this._touched.add(this._key(a)),this._active=e}_changed(){this._framed=!1,this.requestUpdate()}_down(t){if(!this._drag&&(this._pointers.set(t.pointerId,this._at(t)),this._pinch=0,1===this._pointers.size&&(this._moved=!1),this._view.zoomed))try{t.currentTarget.setPointerCapture(t.pointerId)}catch{}}_move(t){const e=this._pointers.get(t.pointerId);if(!e||this._drag)return;const i=this._at(t),a=this._view;if(this._pointers.size>=2){const o=[...this._pointers.entries()].find(([e])=>e!==t.pointerId)[1],s=Math.hypot(i[0]-o[0],i[1]-o[1]),n=[(i[0]+o[0])/2,(i[1]+o[1])/2],r=[(e[0]+o[0])/2,(e[1]+o[1])/2];return this._pinch>0&&s>0&&a.zoomAt(s/this._pinch,n[0],n[1]),a.panBy(n[0]-r[0],n[1]-r[1]),this._pinch=s,this._moved=!0,this._pointers.set(t.pointerId,i),t.preventDefault(),void this._changed()}a.zoomed&&(!this._moved&&Math.hypot(i[0]-e[0],i[1]-e[1])<4||(this._moved=!0,a.panBy(i[0]-e[0],i[1]-e[1]),this._pointers.set(t.pointerId,i),t.preventDefault(),this._changed()))}_up(t){this._pointers.delete(t.pointerId),this._pinch=0,this._moved&&!this._pointers.size&&setTimeout(()=>this._moved=!1,0)}_wheel(t){if(t.deltaY>0&&!this._view.zoomed)return;t.preventDefault();const[e,i]=this._at(t);this._view.zoomAt(Math.exp(.0022*-t.deltaY),e,i),this._changed()}_zoom(t){const e=this._view,i=this._marks()[this._active],a="marking"===this._stage&&i?this._points[this._key(i)]:void 0;if(a){const[i,o]=e.toScreen(a);if(i>=0&&i<=e.vw&&o>=0&&o<=e.vh)return e.zoomAt(t,i,o),void this._changed()}e.zoomAt(t),this._changed()}_pan(t,e){this._view.panBy(t*this._view.vw*.25,e*this._view.vh*.25),this._changed()}_viewKey(t){const e={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]};if("+"===t.key||"="===t.key)this._zoom(ke);else if("-"===t.key)this._zoom(1/ke);else if("0"===t.key)this._fit();else{if(!e[t.key]||!this._view.zoomed)return;this._pan(e[t.key][0],e[t.key][1])}t.preventDefault()}_quarter(){this._view.quarter(),this._changed()}_fine(t){this._view.turn(Number(t.target.value)),this._changed()}_fit(){this._view.fit(),this._changed()}_whole(){this._view.reset(),this._changed()}_scaleFrame(t){const e=this._photo;if(!e)return null;const i=[];for(let a=0;a<t.scale.length;a++){const o=this._points[`${t.key}:${a}`];if(!o)return null;i.push([o[0]*e.width,o[1]*e.height])}if(i.length<2)return null;const a=i[0],o=i[i.length-1],s=Math.hypot(o[0]-a[0],o[1]-a[1]);if(s<1e-6)return null;const n=i.slice(1).map((t,e)=>Math.hypot(t[0]-i[e][0],t[1]-i[e][1])).sort((t,e)=>t-e),r=n.length>>1,l=n.length%2?n[r]:(n[r-1]+n[r])/2;return{axis:[(o[0]-a[0])/s,(o[1]-a[1])/s],spacing:l}}_frameKit(){var t,e;const i=this._photo,a=null!==(t=null==i?void 0:i.profile.tubes)&&void 0!==t?t:[],o=null!==(e=a.find(t=>"ph"===t.key))&&void 0!==e?e:a[a.length-1],s=o&&this._scaleFrame(o);if(!i||!s||this._missing()>0)return!1;const n=(r=[0,0],l=s.axis,-90-Math.atan2(l[1]-r[1],l[0]-r[0])/ve);var r,l;return this._view.frame(Object.values(this._points),n,1.3*s.spacing),this._framed=!0,this.requestUpdate(),!0}_positions(){var t,e;const i={};for(const a of null!==(e=null===(t=this._photo)||void 0===t?void 0:t.profile.tubes)&&void 0!==e?e:[])i[a.key]={tube:this._points[`${a.key}:-1`],strips:a.scale.map((t,e)=>this._points[`${a.key}:${e}`])};return i}async _analyse(){var t;const e=this._photo;if(e&&this.hass&&!(this._missing()>0)&&!this._needsReview()){this._error=null,this._stage="analysing";try{this._result=await this.hass.callWS({type:"poolwise/kit_photo/analyze",entry_id:this.entryId,photo_id:e.photo_id,positions:this._positions(),confirmed:!0}),this._fill(this._result.values),this._result.logged?(this._photo=null,this._logged=null!==(t=this._entered())&&void 0!==t?t:{},this._taskClosed=this.task,this._stage="logged"):this._stage="result"}catch(t){this._fail(t),"kit_error_expired"===this._error?(this._photo=null,this._image="",this._stage="tips"):this._stage="marking"}}}_doubtfulTube(t){const e=this._result;if("manual"===this.mode||!e)return!1;const i=e.tubes&&e.tubes[t];return i?i.doubtful:!e.can_log}async _log(t=!1){var e;if(!this.hass||this._busy)return;const i="manual"===this.mode;if(!i&&!this._result)return;const a=this._entered();if(!a)return void(this._error="kit_error_values");this._error=null;const o=Object.keys(a).filter(t=>this._doubtfulTube(t));if(!o.length||t){this._busy=!0;try{const t=await this.hass.callService("poolwise","log_water_test",{config_entry_id:this.entryId,...a,source:i?"kit":"photo",...o.length?{doubtful:o.length===Object.keys(a).length||o}:{}},void 0,!0,!0),s=null===(e=null==t?void 0:t.response)||void 0===e?void 0:e.notes;this._notes=Array.isArray(s)?s.filter(t=>"string"==typeof t):[],this._discard(),this._logged=a,this._taskClosed=this.task,this._confirm=!1,this._stage="logged"}catch{this._error="kit_error_log"}finally{this._busy=!1}}else this._confirm=!0}render(){return Y`<div class="kit">
      <div class="head">
        <b>${this._t("manual"===this.mode?"kit_manual_title":"kit_title")}</b>
        <button type="button" class="button close" @click=${this._close}>${this._t("kit_close")}</button>
      </div>
      ${this._error?Y`<div class="error" role="alert">${this._t(this._error)}</div>`:J}
      ${this._renderStage()}
    </div>`}_renderStage(){switch(this._stage){case"uploading":return Y`<div class="busy">${this._t("kit_uploading")}</div>`;case"marking":return this._renderMarking();case"analysing":return Y`${this._renderPhoto(!1)}
          <div class="busy">${this._t("kit_analysing")}</div>`;case"result":return this._renderResult();case"manual":return this._renderManual();case"logged":return this._renderLogged();default:return this._renderTips()}}_renderPicker(t,e){return Y`<label class="button ${e?"primary":""} picker camera">
        ${this._t(t)}
        <input type="file" accept="image/*" capture="environment" @change=${this._picked} />
      </label>
      <label class="button picker library">
        ${this._t("kit_choose")}
        <input type="file" accept="image/*" @change=${this._picked} />
      </label>`}_renderTips(){return Y`<div class="tips">
        <span class="muted">${this._t("kit_tips_title")}</span>
        <ul>
          ${["kit_tip_light","kit_tip_background","kit_tip_shadows","kit_tip_strips","kit_tip_straight"].map(t=>Y`<li>${this._t(t)}</li>`)}
        </ul>
      </div>
      <div class="actions">${this._renderPicker("kit_take",!0)}</div>`}_faults(){var t;const e=new Set,i="result"===this._stage?null===(t=this._result)||void 0===t?void 0:t.local.marks:void 0;for(const t of Object.values(null!=i?i:{}))t.forEach(t=>e.add(t));return e}_renderZones(){var t,e;const i=this._view,a=i.scale(),o=[];for(const s of null!==(e=null===(t=this._photo)||void 0===t?void 0:t.profile.tubes)&&void 0!==e?e:[]){const t=this._scaleFrame(s);if(!t)continue;const e=180*Math.atan2(t.axis[1],t.axis[0])/Math.PI+i.angle,n=(s,n,r,l)=>{const d=this._points[s];if(!d)return;const[h,c]=i.toScreen(d),p=Math.max(2,2*n*t.spacing*a),u=Math.max(2,2*r*t.spacing*a);o.push(Y`<span
            class="zone ${l}"
            data-key=${s}
            style="left:${h.toFixed(2)}px;top:${c.toFixed(2)}px;width:${p.toFixed(2)}px;height:${u.toFixed(2)}px;margin:${(-u/2).toFixed(2)}px 0 0 ${(-p/2).toFixed(2)}px;transform:rotate(${e.toFixed(2)}deg)"
          ></span>`)};n(`${s.key}:-1`,.6,.18,"tube"),s.scale.forEach((t,e)=>n(`${s.key}:${e}`,.22,.22,"strip"))}return o}_renderLoupe(){const t=this._drag,e=this._loupe,i=t&&this._points[t.key];if(!t||!e||!i)return J;const a=this._view,o=Math.max(2.5*a.scale(),1.5),s=Math.cos(a.angle*Math.PI/180),n=Math.sin(a.angle*Math.PI/180),r=i[0]*a.width*o,l=i[1]*a.height*o,d=56-(r*s-l*n),h=56-(r*n+l*s),c=e[1]-36-$e>=0,p=Math.min(a.vw-$e,Math.max(0,e[0]-56)),u=c?e[1]-36-$e:Math.min(a.vh-$e,e[1]+36);return Y`<div class="loupe" aria-hidden="true" style="left:${p.toFixed(1)}px;top:${Math.max(0,u).toFixed(1)}px">
      <img
        src=${this._image}
        alt=""
        draggable="false"
        style="width:${(a.width*o).toFixed(2)}px;height:${(a.height*o).toFixed(2)}px;transform:matrix(${s.toFixed(6)},${n.toFixed(6)},${(-n).toFixed(6)},${s.toFixed(6)},${d.toFixed(2)},${h.toFixed(2)})"
      />
      <i></i>
    </div>`}_renderPhoto(t){var e;const i=this._marks(),a=this._view,o=a.scale(),s=null===(e=this._photo)||void 0===e?void 0:e.located,n=new Set("marking"===this._stage&&s?s.doubtful:[]),r=this._faults(),l=this._needsReview();return Y`<div
      class="photo ${t?"editable":""} ${a.zoomed?"zoomed":""}"
      style="padding-top:${(100*a.ratio).toFixed(4)}%"
      tabindex="0"
      role="group"
      aria-label=${this._t("kit_view")}
      @click=${t?this._place:null}
      @pointerdown=${this._down}
      @pointermove=${this._move}
      @pointerup=${this._up}
      @pointercancel=${this._up}
      @pointerleave=${this._up}
      @touchmove=${this._touchMove}
      @wheel=${this._wheel}
      @keydown=${this._viewKey}
    >
      <img
        class="picture"
        src=${this._image}
        alt=""
        draggable="false"
        style="width:${(a.width*o).toFixed(2)}px;height:${(a.height*o).toFixed(2)}px;transform:${a.transform()}"
      />
      ${this._renderZones()}
      ${i.map((e,i)=>{const o=this._key(e),s=this._points[o];if(!s)return J;const[d,h]=a.toScreen(s),c=["mark",e.strip<0?"tube":"strip",e.tube,i===this._active&&t?"active":"",n.has(o)&&!this._touched.has(o)?"doubt":"",r.has(o)?"fault":"",l&&!this._touched.has(o)?"guess":"",this._drag&&this._drag.key===o?"held":""];return Y`<button
          type="button"
          class=${c.filter(Boolean).join(" ")}
          data-key=${o}
          style="left:${d.toFixed(2)}px;top:${h.toFixed(2)}px"
          aria-label=${t?this._t("kit_mark_move",{name:this._markName(e)}):this._markName(e)}
          ?disabled=${!t}
          @pointerdown=${t=>this._grab(t,i)}
          @keydown=${t=>this._markKey(t,i)}
          @click=${e=>{e.stopPropagation(),this._moved?this._moved=!1:t&&(this._active=i)}}
        >
          ${e.strip<0?"":Gt(this.language,e.value,1)}
        </button>`})}
      ${this._renderLoupe()}
    </div>`}_renderControls(){const t=this._view,e=(t,e,i,a,o=!1)=>Y`<button
        type="button"
        class="tool ${t}"
        title=${this._t(e)}
        aria-label=${this._t(e)}
        ?disabled=${o}
        @click=${a}
      >
        ${i}
      </button>`,i=0===this._missing()&&Boolean(this._photo);return Y`<div class="controls">
      <div class="tools">
        ${e("zoom-out","kit_zoom_out","−",()=>this._zoom(1/ke),!t.zoomed)}
        ${e("zoom-in","kit_zoom_in","+",()=>this._zoom(ke),t.zoom>=7.999)}
        ${e("rotate","kit_rotate","⟳ 90°",()=>this._quarter())}
        <button type="button" class="tool text fit" @click=${this._fit}>${this._t("kit_fit")}</button>
        ${i&&!this._framed?Y`<button type="button" class="tool text frame" @click=${()=>this._frameKit()}>
              ${this._t("kit_frame")}
            </button>`:J}
        ${t.whole?J:Y`<button type="button" class="tool text whole" @click=${this._whole}>${this._t("kit_whole")}</button>`}
      </div>
      ${t.zoomed?Y`<div class="tools pan">
            ${e("pan-left","kit_pan_left","←",()=>this._pan(1,0))}
            ${e("pan-up","kit_pan_up","↑",()=>this._pan(0,1))}
            ${e("pan-down","kit_pan_down","↓",()=>this._pan(0,-1))}
            ${e("pan-right","kit_pan_right","→",()=>this._pan(-1,0))}
          </div>`:J}
      <label class="fine">
        <span>${this._t("kit_fine")}</span>
        <input type="range" min="-45" max="45" step="1" .value=${String(t.fine)} @input=${this._fine} />
        <span class="degrees">${this._t("kit_degrees",{value:Gt(this.language,t.fine,0)})}</span>
      </label>
    </div>`}_renderFound(){const t=this._photo;if(!t)return J;const e=t.located,i=[];let a="";return null===t.geometry?i.push(Y`<span>${this._t("kit_no_geometry")}</span>`):e&&"high"===e.confidence&&"located"===t.source?(a="good",i.push(Y`<span>${this._t("kit_found_high")}</span>`)):e&&"medium"===e.confidence&&"located"===t.source?(a="doubt",i.push(Y`<span>${this._t("kit_found_medium")}</span>`),e.reason&&i.push(Y`<span>${this._t(`kit_reason_${e.reason}`)}</span>`),e.doubtful.length&&i.push(Y`<span>${this._t("kit_found_doubtful")}</span>`)):e&&(a="poor",i.push(Y`<span>${this._t("kit_not_found")}</span>`),e.reason&&i.push(Y`<span>${this._t(`kit_reason_${e.reason}`)}</span>`),"template"!==t.source&&i.push(Y`<span>${this._t("kit_manual_marks")}</span>`)),"template"===t.source&&(i.push(Y`<span>${this._t("kit_template")}</span>`),i.push(Y`<button
          type="button"
          class="button ${this._reviewed?"":"primary"} reviewed-button"
          aria-pressed=${this._reviewed?"true":"false"}
          ?disabled=${this._missing()>0}
          @click=${()=>this._reviewed=!this._reviewed}
        >
          ${this._t(this._reviewed?"kit_reviewed_done":"kit_reviewed")}
        </button>`)),this._cropped&&i.push(Y`<span class="muted">${this._t("kit_cropped")}</span>`),i.length?Y`<div class="found ${a}" role="status">${i}</div>`:J}_renderMarking(){const t=this._marks(),e=this._missing(),i=t[this._active],a=this._photo;return Y`${this._renderFound()}
      <div class="hint" aria-live="polite">
        ${i&&!this._points[this._key(i)]?this._t("kit_mark_next",{name:this._markName(i)}):this._t("kit_mark_check")}
      </div>
      ${this._renderPhoto(!0)} ${this._renderControls()}
      <div class="chips">
        ${t.map((t,e)=>Y`<button
              type="button"
              class="chip ${t.tube} ${e===this._active?"active":""} ${this._points[this._key(t)]?"placed":""}"
              aria-pressed=${e===this._active?"true":"false"}
              @click=${()=>this._active=e===this._active?-1:e}
            >
              ${this._markName(t)}
            </button>`)}
      </div>
      <div class="actions">
        <button
          type="button"
          class="button primary analyse"
          ?disabled=${e>0||this._needsReview()}
          @click=${this._analyse}
        >
          ${this._t("kit_analyse")}
        </button>
        ${this._renderPicker("kit_retake",!1)}
        ${a&&a.geometry?Y`<button type="button" class="button locate" ?disabled=${this._locating} @click=${()=>this._locate()}>
              ${this._t(this._locating?"kit_locating":"kit_locate")}
            </button>`:J}
        ${a&&"learned"===a.geometry?Y`<button type="button" class="button forget" ?disabled=${this._locating} @click=${()=>this._locate(!0)}>
              ${this._t("kit_forget")}
            </button>`:J}
        ${e>0?Y`<span class="muted">${this._t("kit_mark_missing",{count:e})}</span>`:J}
      </div>`}_coded(t,e){const i=xe.find(t=>e.endsWith(`_${t}`));let a=i?e.slice(0,-i.length-1):e;return"kit_issue_"===t&&i&&"shadow"===a&&(a="shadow_scale"),this._t(`${t}${a}`,{name:i?this._tubeName(i):""})}_setValue(t,e){this._values={...this._values,[t]:this._text(e)},this._confirm=!1}_renderCompare(t,e){var i,a,o;const s=null===(a=null===(i=this._photo)||void 0===i?void 0:i.profile.tubes.find(e=>e.key===t))||void 0===a?void 0:a.scale,n=e.strips;if(!s||!n||!e.colour||n.length!==s.length)return J;const r=this.language,l=e.colour,d=(null!==(o=this._values[t])&&void 0!==o?o:"").trim().replace(",","."),h=d?Number(d):NaN,c=t=>Math.abs(t-h)<1e-6,p=[];return s.forEach((i,a)=>{if(p.push(Y`<button
          type="button"
          class="cell strip ${e.nearest===i?"nearest":""} ${c(i)?"picked":""}"
          data-value=${String(i)}
          @click=${()=>this._setValue(t,i)}
        >
          <i style="background:${l}"></i><i style="background:${n[a]}"></i>
          <span>${Gt(r,i,1)}</span>
        </button>`),a+1>=s.length)return;const o=Number(((i+s[a+1])/2).toFixed(2));p.push(Y`<button
          type="button"
          class="cell gap ${c(o)?"picked":""}"
          data-value=${String(o)}
          aria-label=${this._t("kit_compare_between",{low:Gt(r,i,1),high:Gt(r,s[a+1],1)})}
          @click=${()=>this._setValue(t,o)}
        >
          <i style="background:${l}"></i
          ><i style="background:linear-gradient(to right, ${n[a]}, ${n[a+1]})"></i>
          <span>·</span>
        </button>`)}),Y`<div class="compare ${t}" role="group" aria-label=${this._t("kit_compare",{name:this._tubeName(t)})}>
      ${p}
    </div>`}_renderResult(){var t;const e=this._result;if(!e)return Y``;const i=this.language,a=t=>"ph"===t?2:1,o=t=>"ph"===t?"":` ${this._t("kit_ppm")}`,s=e.ai&&!e.ai.error?e.ai:null,n=e.can_log,r=null!==(t=this._entered())&&void 0!==t?t:{},l=Object.keys(r).filter(t=>this._doubtfulTube(t)),d=Object.values(e.local.tubes).some(t=>t.strips&&t.colour);return Y`${this._renderPhoto(!1)} ${this._renderControls()}
      <div class="readings">
        ${Object.entries(e.local.tubes).map(([t,n])=>{var r;const l=s?s[t]:null,d=n.range,h=null!==(r=n.above)&&void 0!==r?r:null;return Y`<div class="reading ${t} ${this._doubtfulTube(t)?"doubtful":""}">
            <span class="name"
              >${xe.includes(t)?this._t(`kit_name_${t}`):t}</span
            >
            <span class="value">
              <small class="muted">${this._t("kit_local")}</small>
              ${null!==h?Y`<b class="range above">${this._t("kit_more_than",{value:`${Gt(i,h,1)}${o(t)}`})}</b>`:d?Y`<b class="range"
                      >${null===d[1]?this._t("kit_or_more",{value:`${Gt(i,d[0],1)}${o(t)}`}):`${this._t("kit_between",{low:Gt(i,d[0],1),high:Gt(i,d[1],1)})}${o(t)}`}</b
                    >`:null===n.value||null===n.uncertainty?Y`<b>—</b>`:Y`<b
                        >${this._t("kit_value",{value:Gt(i,n.value,a(t)),doubt:Gt(i,n.uncertainty,a(t))})}${o(t)}</b
                      >
                      ${n.between?Y`<small class="muted"
                            >${this._t("kit_between",{low:Gt(i,n.between[0],1),high:Gt(i,n.between[1],1)})}</small
                          >`:J}`}
            </span>
            ${e.ai?Y`<span class="value ai">
                  <small class="muted">${this._t("kit_ai")}</small>
                  <b>${"number"==typeof l?`${Gt(i,l,a(t))}${o(t)}`:"—"}</b>
                </span>`:J}
            ${this._renderCompare(t,n)}
          </div>`})}
      </div>
      ${d?Y`<div class="muted compare-hint">${this._t("kit_compare_hint")}</div>`:J}
      ${s&&s.notes?Y`<div class="notes muted">${this._t("kit_ai")}: ${s.notes}</div>`:J}
      ${e.local.issues.length?Y`<ul class="issues">
            ${e.local.issues.map(t=>Y`<li>${this._coded("kit_issue_",t)}</li>`)}
          </ul>`:J}
      ${e.local.warnings.length?Y`<ul class="warnings">
            ${e.local.warnings.map(t=>Y`<li>${this._coded("kit_warn_",t)}</li>`)}
          </ul>`:J}
      <div class="verdict ${n?"good":"poor"}" role="status">
        ${this._t(`kit_verdict_${e.verdict}`)}
      </div>
      ${this._renderFields()}
      ${this._confirm?Y`<div class="confirm" role="alertdialog" aria-label=${this._t("kit_doubtful")}>
            <span
              >${l.length&&l.length<Object.keys(r).length?this._t("kit_doubtful_some",{names:l.map(t=>this._tubeName(t)).join(", ")}):this._t("kit_doubtful")}</span
            >
            <div class="actions">
              <button type="button" class="button primary sure" ?disabled=${this._busy} @click=${()=>this._log(!0)}>
                ${this._t("kit_log_anyway")}
              </button>
              <button type="button" class="button unsure" @click=${()=>this._confirm=!1}>
                ${this._t("kit_cancel")}
              </button>
            </div>
          </div>`:Y`<div class="actions">
            <button
              type="button"
              class="button ${n?"primary":""} log"
              ?disabled=${this._busy}
              @click=${()=>this._log()}
            >
              ${this._t("kit_log")}
            </button>
            ${this._renderPicker("kit_retake",!n)}
            <button type="button" class="button marks" @click=${()=>this._stage="marking"}>
              ${this._t("kit_fix_marks")}
            </button>
          </div>`}`}_renderFields(){return Y`<div class="fields">
      ${xe.map(t=>{var e;return Y`<label class="field ${t}">
          <span>${this._t(`kit_field_${t}`)}</span>
          <input
            type="text"
            inputmode="decimal"
            autocomplete="off"
            .value=${null!==(e=this._values[t])&&void 0!==e?e:""}
            @input=${e=>{this._values={...this._values,[t]:e.target.value},this._confirm=!1}}
          />
        </label>`})}
    </div>`}_renderManual(){return Y`<div class="hint">${this._t("kit_manual_hint")}</div>
      ${this._renderFields()}
      <div class="actions">
        <button type="button" class="button primary log" ?disabled=${this._busy} @click=${()=>this._log()}>
          ${this._t("kit_log")}
        </button>
        <button type="button" class="button" @click=${this._close}>${this._t("kit_cancel")}</button>
      </div>`}_renderLogged(){const t=this._logged,e=[];return"number"==typeof t.free_chlorine&&e.push(this._t("kit_logged_chlorine",{value:Gt(this.language,t.free_chlorine,1)})),"number"==typeof t.ph&&e.push(this._t("kit_logged_ph",{value:Gt(this.language,t.ph,2)})),Y`<div class="verdict good logged" role="status">
        ${this._t("kit_logged",{values:e.join(", ")})}${this._taskClosed?` ${this._t("kit_logged_task")}`:""}
      </div>
      ${this._notes.map(t=>Y`<div class="verdict doubtful log-note" role="status">${t}</div>`)}
      <div class="actions">
        <button type="button" class="button primary done" @click=${this._close}>${this._t("kit_close")}</button>
      </div>`}}Ce.prepare=async function(t){const e=await Pe(t);try{return Ee(e)}finally{URL.revokeObjectURL(e.url)}},Ce.properties={hass:{attribute:!1},entryId:{attribute:!1},language:{attribute:!1},mode:{attribute:!1},task:{attribute:!1},_stage:{state:!0},_values:{state:!0},_confirm:{state:!0},_logged:{state:!0},_image:{state:!0},_photo:{state:!0},_points:{state:!0},_active:{state:!0},_result:{state:!0},_error:{state:!0},_busy:{state:!0},_reviewed:{state:!0},_locating:{state:!0},_cropped:{state:!0},_loupe:{state:!0}},Ce.styles=p`
    :host {
      display: block;
    }
    .kit {
      padding: 12px 14px;
      border-radius: 16px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.14));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
      font-size: 13px;
    }
    .kit > * + * {
      margin-top: 10px;
    }
    .head {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .muted {
      color: var(--pw-muted, #6b7280);
    }
    .tips ul,
    .issues,
    .warnings {
      margin: 4px 0 0;
      padding-left: 18px;
    }
    .issues {
      color: var(--pw-bad, #db4437);
    }
    .warnings {
      color: var(--pw-warn, #e59a00);
    }
    .error {
      color: var(--pw-bad, #db4437);
      font-weight: 600;
    }
    .busy {
      color: var(--pw-muted, #6b7280);
    }
    .hint {
      font-weight: 600;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      margin: 6px -4px -4px;
    }
    .actions > * {
      margin: 4px;
    }
    .button {
      display: inline-flex;
      align-items: center;
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      padding: 7px 14px;
      border-radius: 999px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
      cursor: pointer;
    }
    .button.primary {
      border-color: var(--pw-accent, #03a9f4);
      color: var(--pw-accent, #03a9f4);
    }
    .button[disabled] {
      opacity: 0.45;
      cursor: default;
    }
    .button.close {
      padding: 3px 10px;
      font-size: 12px;
    }
    .picker {
      position: relative;
      overflow: hidden;
    }
    .picker input {
      position: absolute;
      left: 0;
      top: 0;
      width: 100%;
      height: 100%;
      opacity: 0;
      cursor: pointer;
    }
    .photo {
      position: relative;
      height: 0;
      border-radius: 10px;
      overflow: hidden;
      background: rgba(0, 0, 0, 0.35);
      outline: none;
      -webkit-user-select: none;
      user-select: none;
      -webkit-touch-callout: none;
      /* Not zoomed, a finger on the photo still scrolls the page. */
      touch-action: pan-y;
    }
    .photo:focus {
      box-shadow: 0 0 0 2px var(--pw-accent, #03a9f4);
    }
    .photo.zoomed {
      touch-action: none;
      cursor: grab;
    }
    .photo.editable {
      cursor: crosshair;
    }
    .photo img {
      position: absolute;
      left: 0;
      top: 0;
      max-width: none;
      transform-origin: 0 0;
      pointer-events: none;
    }
    .zone {
      position: absolute;
      box-sizing: border-box;
      border: 1px solid rgba(255, 255, 255, 0.95);
      box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.65);
      pointer-events: none;
    }
    .zone.tube {
      border-radius: 3px;
    }
    .mark {
      position: absolute;
      box-sizing: border-box;
      width: 26px;
      height: 26px;
      margin: -13px 0 0 -13px;
      padding: 0;
      border-radius: 50%;
      border: 2px solid #fff;
      box-shadow: 0 0 0 1px #000;
      /* A ring: the colour under the mark stays in sight. */
      background: none;
      color: #fff;
      font: inherit;
      font-size: 9px;
      font-weight: 700;
      line-height: 22px;
      text-align: center;
      text-shadow:
        0 0 2px #000,
        0 0 2px #000;
      cursor: grab;
      /* A finger on a mark moves the mark, never the page. */
      touch-action: none;
    }
    .mark::after {
      /* Room for a finger around the ring. */
      content: "";
      position: absolute;
      left: -10px;
      top: -10px;
      right: -10px;
      bottom: -10px;
      border-radius: 50%;
    }
    .mark.tube {
      width: 20px;
      height: 20px;
      margin: -10px 0 0 -10px;
    }
    .mark[disabled] {
      pointer-events: none;
      cursor: default;
    }
    .mark.active {
      border-color: var(--pw-accent, #03a9f4);
      box-shadow:
        0 0 0 1px #000,
        0 0 0 4px rgba(3, 169, 244, 0.45);
    }
    .mark.guess {
      border-style: dashed;
    }
    .mark.doubt {
      border-color: var(--pw-warn, #e59a00);
      border-style: dashed;
      box-shadow:
        0 0 0 1px #000,
        0 0 0 5px rgba(229, 154, 0, 0.5);
    }
    .mark.fault {
      border-color: var(--pw-bad, #db4437);
      box-shadow:
        0 0 0 1px #000,
        0 0 0 6px rgba(219, 68, 55, 0.55);
    }
    .mark.held {
      opacity: 0.4;
    }
    .loupe {
      position: absolute;
      z-index: 3;
      width: 112px;
      height: 112px;
      border-radius: 50%;
      overflow: hidden;
      box-sizing: border-box;
      border: 2px solid #fff;
      box-shadow:
        0 0 0 1px #000,
        0 4px 14px rgba(0, 0, 0, 0.5);
      background: #000;
      pointer-events: none;
    }
    .loupe i {
      position: absolute;
      left: 50%;
      top: 50%;
      width: 14px;
      height: 14px;
      margin: -9px 0 0 -9px;
      border: 2px solid #fff;
      border-radius: 50%;
      box-shadow: 0 0 0 1px #000;
    }
    .controls > * + * {
      margin-top: 6px;
    }
    .tools {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      margin: -3px;
    }
    .tool {
      margin: 3px;
      min-width: 38px;
      height: 32px;
      padding: 0 10px;
      font: inherit;
      font-size: 15px;
      font-weight: 600;
      border-radius: 999px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
      cursor: pointer;
    }
    .tool.text,
    .tool.rotate {
      font-size: 12px;
    }
    .tool[disabled] {
      opacity: 0.45;
      cursor: default;
    }
    .fine {
      display: flex;
      align-items: center;
      font-size: 12px;
      color: var(--pw-muted, #6b7280);
    }
    .fine input {
      flex: 1 1 60px;
      min-width: 0;
      margin: 0 8px;
    }
    .fine .degrees {
      min-width: 30px;
      text-align: right;
    }
    .found {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      padding: 8px 10px;
      border-radius: 10px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      overflow-wrap: anywhere;
    }
    .found > * + * {
      margin-top: 4px;
    }
    .found.good {
      border-color: var(--pw-ok, #2e9e5b);
    }
    .found.doubt {
      border-color: var(--pw-warn, #e59a00);
    }
    .found.poor {
      border-color: var(--pw-bad, #db4437);
    }
    .chips {
      display: flex;
      flex-wrap: wrap;
      margin: 6px -3px -3px;
    }
    .chip {
      margin: 3px;
      font: inherit;
      font-size: 11px;
      padding: 3px 9px;
      border-radius: 999px;
      border: 1px dashed var(--pw-panel-border, rgba(127, 127, 127, 0.4));
      background: none;
      color: var(--pw-muted, #6b7280);
      cursor: pointer;
    }
    .chip.placed {
      border-style: solid;
      color: var(--pw-text, inherit);
    }
    .chip.active {
      border-color: var(--pw-accent, #03a9f4);
      color: var(--pw-accent, #03a9f4);
    }
    .reading {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      padding: 6px 0;
      border-top: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.14));
    }
    .reading .name {
      width: 70px;
      font-weight: 600;
    }
    .reading .value {
      flex: 1 1 110px;
    }
    .reading b {
      font-size: 16px;
      margin: 0 4px;
      white-space: nowrap;
    }
    .reading .value small + b + small {
      display: block;
    }
    .reading.doubtful .name {
      color: var(--pw-warn, #e59a00);
    }
    .compare {
      display: flex;
      flex: 1 1 100%;
      align-items: stretch;
      margin-top: 6px;
    }
    .cell {
      display: flex;
      flex: 1 1 0;
      flex-direction: column;
      min-width: 0;
      margin: 0 1px;
      padding: 0;
      overflow: hidden;
      border-radius: 6px;
      border: 2px solid transparent;
      background: none;
      color: var(--pw-text, inherit);
      font: inherit;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .cell.gap {
      flex: 0.45 1 0;
      color: var(--pw-muted, #6b7280);
    }
    .cell i {
      display: block;
      height: 18px;
    }
    .cell span {
      padding: 2px 0;
      text-align: center;
      white-space: nowrap;
    }
    .cell.nearest {
      border-color: var(--pw-muted, #6b7280);
    }
    .cell.picked {
      border-color: var(--pw-accent, #03a9f4);
    }
    .compare-hint {
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    .verdict {
      font-weight: 600;
    }
    .fields {
      display: flex;
      flex-wrap: wrap;
      margin: 6px -4px -4px;
    }
    .field {
      display: flex;
      flex-direction: column;
      flex: 1 1 110px;
      min-width: 0;
      margin: 4px;
      font-size: 12px;
      color: var(--pw-muted, #6b7280);
    }
    .field input {
      box-sizing: border-box;
      width: 100%;
      min-width: 0;
      margin-top: 3px;
      padding: 6px 10px;
      font: inherit;
      font-size: 15px;
      font-weight: 600;
      border-radius: 10px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
    }
    .confirm {
      padding: 8px 10px;
      border-radius: 10px;
      border: 1px solid var(--pw-warn, #e59a00);
      font-weight: 600;
    }
    .issues li,
    .warnings li,
    .confirm span,
    .verdict,
    .hint {
      overflow-wrap: anywhere;
    }
    .log-note {
      margin-top: 6px;
      font-weight: 500;
      color: var(--pw-warn, #b7791f);
    }
    .verdict.good {
      color: var(--pw-ok, #2e9e5b);
    }
    .verdict.poor {
      color: var(--pw-bad, #db4437);
    }
  `;class Ne{constructor(t){this._changed=t,this.step=0,this.settled=!1,this._running=!1,this._slowWindows=0}reset(){this.stop(),this.step=0,this.fps=void 0,this.settled=!1,this._slowWindows=0}run(t){this._running||this.settled||this.step>=t||(this._running=!0,this._slowWindows=0,this._timer=window.setTimeout(()=>this._sample(t),5e3))}stop(){this._running=!1,void 0!==this._timer&&window.clearTimeout(this._timer),void 0!==this._frame&&window.cancelAnimationFrame(this._frame),this._timer=void 0,this._frame=void 0}_sample(t){this._timer=void 0;const e=[];let i=0,a=0;const o=s=>{this._running&&(i?e.push(s-a):i=s,a=s,s-i<3e3?this._frame=window.requestAnimationFrame(o):(this._frame=void 0,this._judge(e,t)))};this._frame=window.requestAnimationFrame(o)}_judge(t,e){const i=document.hidden?void 0:function(t){if(t.length<3)return;const e=[...t].sort((t,e)=>t-e),i=e[Math.floor(e.length/2)];return i>0?1e3/i:void 0}(t);return void 0===i?(this._running=!1,void this.run(e)):(this.fps=Math.round(i),(t=>t<27)(i)?(this._slowWindows+=1,void(this._slowWindows<2?this._sample(e):(this._running=!1,this.step+=1,this._changed(),this.run(e)))):(this._running=!1,this.settled=!0,void this._changed()))}}const Le=36e5,Te=24*Le,je=new Set(["dosing","dose_requested"]),Fe=new Set(["mixing","pump_off","waiting_flow","reading_settling"]),De={vacuum:["cleaning_start","cleaning_start_waste"],backwash:["backwash_start"],clean_filter:["backwash_start"],prepare_filter:["backwash_start"]},He={vacuum:"cleaning_floor_clean",confirm_mud:"mud_yes"},qe={filter_washed:"filter_washed",basket_only:"filter_basket",no:"filter_no"},Re=["acid","chlorine"],Oe=[0,1,2,3,4,5,6],Be=[0,1,2,3,4],Ue={acid:{bubbles:374,x:346,y:93},chlorine:{bubbles:352,x:370,y:97}},We={sunny:"M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM12 1v3M12 20v3M1 12h3M20 12h3M4.200 4.200l2.100 2.100M17.700 17.700l2.100 2.100M4.200 19.800l2.100-2.100M17.700 6.300l2.100-2.100","clear-night":"M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z",cloudy:"M7 19a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 9.500a4.750 4.750 0 0 1-.500 9.500H7z",partlycloudy:"M8 5a4 4 0 0 1 7.500 1.500M8 5 6.500 3.500M12 2v1.500M3.500 8H5M8 20a4 4 0 0 1-.500-7.970A5.500 5.500 0 0 1 18 11.500a4.250 4.250 0 0 1-.500 8.500H8z",rainy:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 18l-1 3M12 18l-1 3M16 18l-1 3",snowy:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 19h.010M12 19h.010M16 19h.010M10 22h.010M14 22h.010",lightning:"M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM13 12l-3 5h4l-3 5",fog:"M7 13a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 3.500a4.750 4.750 0 0 1-.500 9.500H7zM4 17h16M6 21h12",windy:"M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8a2.500 2.500 0 1 1-2.500 2.500"},Ie={heavy_rain:"rainy",mud_rain:"rainy",rain:"rainy",storm:"lightning",wind:"windy",coastal:"windy",heat:"sunny",frost:"snowy",cold:"snowy",dust:"fog",other:"cloudy"},Ve=["heavy_rain","storm","mud_rain","wind","heat","frost"],Ge=["skimmers","main_drain","cleaner","mixed"],Ke=["rain","storm","wind","heat","cold","coastal","dust","other"],Xe=["yellow","orange","red"],Ye=["forecast","alert_entities","aemet","dust"],Qe=["key_expired","key_rejected","unavailable","no_answer"],Ze=864e5,Je={pouring:"rainy",hail:"rainy","snowy-rainy":"snowy","lightning-rainy":"lightning","windy-variant":"windy",exceptional:"cloudy"};function ti(t){const e=new Date(t);return`${String(e.getHours()).padStart(2,"0")}:${String(e.getMinutes()).padStart(2,"0")}`}function ei(t,e,i){let a=`M0 ${t}`;for(let t=0;t<800;t+=i)a+=` q ${i/4} ${-e} ${i/2} 0 t ${i/2} 0`;return`${a} V 170 H 0 Z`}const ii=[ei(44,7,200),ei(50,5,160),ei(56,4,100)];function ai(t,e,i,a){const o=a*Math.PI/180;return[t+i*Math.cos(o),e+i*Math.sin(o)]}function oi(t,e,i,a,o){const[s,n]=ai(t,e,i,a),[r,l]=ai(t,e,i,o),d=o-a>180?1:0;return`M ${s.toFixed(2)} ${n.toFixed(2)} A ${i} ${i} 0 ${d} 1 ${r.toFixed(2)} ${l.toFixed(2)}`}class si extends Yt{constructor(){super(...arguments),this._history={at:0,ph:[],orp:[],pump:[]},this._visible=!0,this._onScreen=!0,this._detail=null,this._weatherOpen=!1,this._suction=!1,this._logging=null,this._logValue="",this._logError=!1,this._pump=null,this._pumpError=!1,this._prime=null,this._primeError=null,this._kit="",this._notice=null,this._noticeTimer=0,this._animating=!1,this._dosing=!1,this._wasDosing=!1,this._meter=new Ne(()=>this.requestUpdate()),this._reported="",this._onVisibility=()=>this._syncVisible(),this._fetching=!1,this._settled=!1,this.breakpoints={wide:620,narrow:380}}static getConfigElement(){return document.createElement("poolwise-card-editor")}static getStubConfig(){return{theme:"glass"}}setConfig(t){if(!t)throw new Error("Invalid configuration");this._config={...t}}getCardSize(){return 9}getGridOptions(){return{columns:12,min_columns:4,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>{this._maybeFetchHistory(),this._visible&&this.requestUpdate()},6e4),"IntersectionObserver"in window&&(this._observer=new IntersectionObserver(t=>{this._onScreen=t.some(t=>t.isIntersecting),this._syncVisible()}),this._observer.observe(this)),document.addEventListener("visibilitychange",this._onVisibility),this._syncVisible(),this._settled=!1,this._settle=window.setTimeout(()=>{this._settled=!0,this.requestUpdate()},3e3)}willUpdate(t){super.willUpdate(t),this._pump&&this._pumpAction()!==this._pump&&(this._pump=null)}updated(t){var e;const i=this._settled&&this._show("show_pool")&&"full"===this.effects()&&"full"!==(null===(e=this._config)||void 0===e?void 0:e.background_effects);if(this._visible&&this._pool&&i&&function(){if(Lt||!0===Nt)return;if(!1===Nt)return;Lt=!0;const t=[];let e=0,i=0;const a=o=>{e?t.push(o-i):e=o,i=o,o-e<2e3?window.requestAnimationFrame(a):(Lt=!1,!document.hidden&&t.length&&(t.sort((t,e)=>t-e),Nt=t[Math.floor(t.length/2)]>40,Nt&&Tt.forEach(t=>t())))};window.requestAnimationFrame(a)}(),this._dosing&&!this._wasDosing){const t=this._meter.step>0;this._meter.reset(),t&&this.requestUpdate()}this._wasDosing=this._dosing;const a=this._steps();if(this._settled&&this._visible&&this._animating&&a>0?this._meter.run(a):this._meter.stop(),this._report(),t.has("_pump")){const e=this._pump?".pump-dialog .back":t.get("_pump")?"button.pump-chip":null,i=e?this.renderRoot.querySelector(e):null;i&&i.focus()}}_syncVisible(){const t=this._onScreen&&!document.hidden;t!==this._visible&&(this._visible=t)}disconnectedCallback(){var t;super.disconnectedCallback(),window.clearInterval(this._timer),window.clearTimeout(this._settle),window.clearTimeout(this._noticeTimer),this._meter.stop(),null===(t=this._observer)||void 0===t||t.disconnect(),document.removeEventListener("visibilitychange",this._onVisibility)}poolReady(){this._history={at:0,ph:[],orp:[],pump:[]},this._maybeFetchHistory()}_show(t){var e,i;return!1!==(null===(e=this._config)||void 0===e?void 0:e[t])&&"off"!==(null===(i=this._config)||void 0===i?void 0:i[t])}_weatherMode(){var t;const e=null===(t=this._config)||void 0===t?void 0:t.show_weather;return!1===e||"off"===e?"off":"always"===e?"always":"auto"}_maybeFetchHistory(){if(!this.hass||!this._pool||this._fetching)return;const t=Date.now();if(t-this._history.at<3e5)return;const e=this._pool,i=e.entities.ph,a=e.entities.orp,o=e.entities.pump_running,s=new Date(t-24*Le);this._fetching=!0,xt(this.hass,[i,a,o],s,new Date(t)).then(e=>{const n={start:s.getTime(),end:t};this._history={at:t,ph:At(kt(e[i]),n,144),orp:At(kt(e[a]),n,144),pump:$t(e[o],t)}}).catch(()=>{this._history={...this._history,at:t}}).finally(()=>{this._fetching=!1})}renderCard(){if(!this._config||!this.hass)return Y``;if(!this._pool)return Y`<ha-card>
        <div class="message">
          ${this._failed?Y`<b>${Vt(this._lang,"error")}</b>${Vt(this._lang,"error_hint")}`:Vt(this._lang,"loading")}
        </div>
      </ha-card>`;const t=this._show("show_gauges"),e=this._animation();return Y`<ha-card
      class="anim-${e.level} ${e.still?"anim-still":""} ${e.reduced?"anim-reduced":""} ${this._visible?"":"paused"}"
    >
      ${this._renderHeader()}
      <div class="layout">
        ${this._show("show_pool")?this._renderPool():J}
        ${t?Y`<div class="gauges">
              ${this._renderGauge("ph","acid")}${this._renderGauge("orp","chlorine")}
            </div>`:J}
        ${this._show("show_timeline")?this._renderTimeline():J}
        ${this._show("show_bottles")?this._renderBottles():J}
        ${this._renderWeatherSection()}
        ${this._show("show_tasks")?this._renderTasks():J}
        ${this._renderNotice()}
        ${this._renderKitPhoto()}
        ${this._show("show_probes")?this._renderProbes():J}
        ${this._show("show_care")?this._renderCare():J}
        ${this._show("show_cost")?this._renderCost():J}
        ${this._show("show_explanation")?this._renderExplanation():J}
      </div>
    </ha-card>`}_renderHeader(){var t,e;const i=this._lang,a=this.entity("filtration_status"),o="boost"===(null==a?void 0:a.state)?"warn":"running"===(null==a?void 0:a.state)?"accent":"pending"===(null==a?void 0:a.state)?"":"ok";return Y`<div class="header">
      <svg class="logo" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M2 16c1.7 0 1.7 1.5 3.3 1.5S7 16 8.700 16s1.700 1.500 3.300 1.500S13.700 16 15.300 16s1.700 1.500 3.400 1.500S20.300 16 22 16M2 20c1.700 0 1.700 1.500 3.300 1.500S7 20 8.700 20s1.700 1.500 3.300 1.500 1.700-1.500 3.300-1.500 1.700 1.500 3.400 1.500S20.300 20 22 20"
        />
        <path d="M12 3c2.600 3 4 5 4 7a4 4 0 0 1-8 0c0-2 1.400-4 4-7z" />
      </svg>
      <div class="title">${(null===(t=this._config)||void 0===t?void 0:t.title)||(null===(e=this._pool)||void 0===e?void 0:e.title)||"PoolWise"}</div>
      ${this.on("interlock_alarm")?Y`<span class="chip bad">${this._alarmIcon()}${Vt(i,"interlock")}</span>`:J}
      ${this.on("urgency")?Y`<span class="chip warn"><span class="dot"></span>${Vt(i,"urgency")}</span>`:J}
      ${a?Y`<span class="chip ${o}"
            ><span class="dot"></span>${this.stateText("filtration_status")}</span
          >`:J}
    </div>`}_alarmIcon(){return Y`<svg class="alarm-icon" viewBox="0 0 24 24" role="img" aria-label=${Vt(this._lang,"alarm")}>
      <path d=${"M12 2 1 21h22L12 2zm-1 7h2v6h-2V9zm0 8h2v2h-2v-2z"} />
    </svg>`}_hasPump(t){var e,i,a;return!1!==(null===(a=null===(i=null===(e=this._pool)||void 0===e?void 0:e.settings.dosing)||void 0===i?void 0:i[t])||void 0===a?void 0:a.pump)}_hasBottle(t){var e,i,a;return!1!==(null===(a=null===(i=null===(e=this._pool)||void 0===e?void 0:e.settings.dosing)||void 0===i?void 0:i[t])||void 0===a?void 0:a.bottle)}_requested(){var t;const e=null===(t=this._config)||void 0===t?void 0:t.dosing_animation;return"off"===e||"full"===e?e:"simple"}_steps(){var t;const e=this._requested();return"off"===e||Ct()||!0===(null===(t=this._config)||void 0===t?void 0:t.force_animation)?0:"full"===e?3:2}_animation(){let t=this._requested();if("off"===t)return{level:t,still:!1,reduced:!1};if(Ct())return{level:"simple",still:!0,reduced:!1};const e=this._steps();let i=Math.min(this._meter.step,e);return"full"===t&&i>0&&(t="simple",i-=1),{level:t,still:i>=2,reduced:1===i}}_applied(){const t=this._animation();return"off"===t.level?"off":t.still?"still":t.reduced?`${t.level}-reduced`:t.level}_report(){if(!this._config||!this._pool)return;const t=this._requested(),e=this._applied(),i=this._meter.fps;let a="not-measured";"off"===t?a="off":Ct()?a="reduced-motion":!0===this._config.force_animation?a="forced":this._meter.step>0?a="slow-frames":this._meter.settled&&(a="measured"),this.setAttribute("data-animation-requested",t),this.setAttribute("data-animation-applied",e),this.setAttribute("data-animation-reason",a),void 0===i?this.removeAttribute("data-animation-fps"):this.setAttribute("data-animation-fps",String(i));const o=`requested=${t} applied=${e} reason=${a} fps=${null!=i?i:"-"}`;(void 0!==i||e!==t)&&o!==this._reported&&(this._reported=o,console.info(`PoolWise card: dose animation ${o}`))}_dose(t){var e,i,a;if(!this._hasPump(t))return{kind:"idle"};const o=this.entity(`${t}_dose`),s="acid"===t?null===(e=this._pool)||void 0===e?void 0:e.sources.acid_pump_state:null===(i=this._pool)||void 0===i?void 0:i.sources.chlorine_pump_state,n=!0===yt(this.hass,s);if("priming"===(null==o?void 0:o.state))return{kind:"priming",sensor:o};if("no_flow"===(null==o?void 0:o.state)||n&&!1===this.on("pump_running"))return{kind:"no_flow",sensor:o};if("dosing"===(null==o?void 0:o.state)||n)return{kind:"dosing",sensor:o};if(!o){const e=null===(a=this.entity(`${t}_status`))||void 0===a?void 0:a.state;return{kind:e&&je.has(e)?"dosing":"idle"}}const r=o.attributes.last_dose;if(r&&"object"==typeof r){const t=this._age(r.ended_at);if(null!==t&&t<18e5)return{kind:"last",sensor:o,last:r}}return{kind:"idle",sensor:o}}_amount(t,e="mL",i=1e3){const a=this._lang,o=t>=i;return"g"===e?o?`${Gt(a,t/1e3,1)} kg`:`${Gt(a,t,0)} g`:o?`${Gt(a,t/1e3,1)} L`:`${Gt(a,t,0)} mL`}_response(t,e){if("number"!=typeof e||!Number.isFinite(e))return null;const i=e>0?"+":e<0?"−":"±",a=Math.abs(e);return"acid"===t?`${i}${Gt(this._lang,a,2)} pH`:`${i}${Gt(this._lang,a,0)} mV`}_toggleDetail(t){this._detail=this._detail===t?null:t,this._detail&&(this._pump=null)}_pumpAction(){if(!this._show("show_pump_button"))return null;if(!0===this.on("boost_active")&&this.eid("cancel_boost"))return"cancel";const t=this.on("pump_running");return!0===t?"reason":!1===t&&this.eid("boost")?"start":null}_togglePump(){this._pumpError=!1,this._pump=this._pump?null:this._pumpAction(),this._pump&&(this._detail=null,this._suction=!1)}_suctionNow(){var t;const e=null===(t=this.entity("suction"))||void 0===t?void 0:t.state;return e&&Ge.includes(e)?e:null}_toggleSuction(){this._suction=!this._suction,this._suction&&(this._pump=null,this._detail=null)}_setSuction(t){const e=this.eid("suction");this._suction=!1,this.hass&&e&&t!==this._suctionNow()&&Promise.resolve(this.hass.callService("select","select_option",{entity_id:e,option:t})).catch(()=>{})}_renderSuctionChip(){const t=this._suctionNow();if(!t)return J;const e=this._lang,i=Vt(e,`suction_${t}`);return Y`<button
      type="button"
      class="chip pill suction-chip"
      aria-haspopup="dialog"
      aria-expanded=${this._suction?"true":"false"}
      title=${`${Vt(e,"suction_title")}: ${i}`}
      @click=${this._toggleSuction}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${"M3 8v10l9-5-9-5zm18 0-9 5 9 5V8zM11 4h2v7h-2V4zM8 2h8v2.500H8V2z"} /></svg>${i}
    </button>`}_renderSuctionDialog(){const t=this._suctionNow();if(!this._suction||!t)return J;const e=this._lang;return Y`<div
      class="pump-dialog suction"
      role="dialog"
      aria-label=${Vt(e,"suction_title")}
      @keydown=${t=>{"Escape"!==t.key&&"Esc"!==t.key||(t.stopPropagation(),this._suction=!1)}}
    >
      <div class="dialog-body">
        <b>${Vt(e,"suction_question")}</b>
        <div class="suction-options">
          ${Ge.map(i=>Y`<button
                type="button"
                class="dialog-button ${i===t?"confirm":""}"
                aria-pressed=${i===t?"true":"false"}
                @click=${()=>this._setSuction(i)}
              >
                ${Vt(e,`suction_${i}`)}
              </button>`)}
        </div>
        <p class="note">${Vt(e,"suction_note")}</p>
      </div>
      <div class="dialog-actions">
        <button type="button" class="dialog-button back" @click=${()=>this._suction=!1}>
          ${Vt(e,"pump_close")}
        </button>
      </div>
    </div>`}_pumpKey(t){"Escape"!==t.key&&"Esc"!==t.key||(t.stopPropagation(),this._pump=null)}_confirmPump(){const t=this._pump;if(!this.hass||!t||"reason"===t||t!==this._pumpAction())return;const e=this.eid("cancel"===t?"cancel_boost":"boost");e&&(this._pumpError=!1,Promise.resolve(this.hass.callService("button","press",{entity_id:e})).then(()=>{this._pump===t&&(this._pump=null)}).catch(()=>{this._pumpError=!0}))}_boostHours(){const t=this.value("boost_duration");return null===t?null:Gt(this._lang,t,t%1?1:0)}_boostLeft(){var t;const e=null===(t=this.entity("boost_end"))||void 0===t?void 0:t.state;if(!0!==this.on("boost_active")||!e)return"";const i=Math.max(0,Math.round((Date.parse(e)-Date.now())/6e4));return Number.isFinite(i)?i>=60?`${Math.floor(i/60)} h ${String(i%60).padStart(2,"0")} min`:`${i} min`:""}_renderPumpDialog(t){const e=this._pump;if(!e)return J;const i=this._lang;let a,o,s=null;if("start"===e){const t=this._boostHours();a=null!==t?Vt(i,"pump_start_question",{hours:t}):Vt(i,"pump_start_question_plain"),o=Y`<p class="note">${Vt(i,"pump_start_note")}</p>`,s=Vt(i,"pump_start")}else if("cancel"===e){const t=this._boostLeft();a=Vt(i,"pump_cancel_question"),o=Y`<p class="note">
        ${t?Y`${Vt(i,"boost_left",{time:t})}. `:J}${Vt(i,"pump_cancel_note")}
      </p>`,s=Vt(i,"boost_cancel")}else{const e=this.stateText("filtration_status"),s=this.entity("explanation"),n=s?String(s.attributes.text||s.state):"";a=e?`${t} · ${e}`:t,o=Y`${n?Y`<p class="reason">${n}</p>`:J}
        <p class="note">${Vt(i,"pump_reason_note")}</p>`}return Y`<div
      class="pump-dialog ${e}"
      role="dialog"
      aria-label=${a}
      @keydown=${this._pumpKey}
    >
      <div class="dialog-body">
        <b>${a}</b>
        ${o}
        ${this._pumpError?Y`<p class="failed">${this._alarmIcon()}${Vt(i,"pump_failed")}</p>`:J}
      </div>
      <div class="dialog-actions">
        <button type="button" class="dialog-button back" @click=${()=>this._pump=null}>
          ${Vt(i,s?"pump_back":"pump_close")}
        </button>
        ${s?Y`<button type="button" class="dialog-button confirm" @click=${this._confirmPump}>
              ${s}
            </button>`:J}
      </div>
    </div>`}_mixing(t){const e=this.entity(`${t}_status`),i=null==e?void 0:e.attributes.mixing_dose;if(!e||!i||"object"!=typeof i)return null;if(!Fe.has(e.state))return null;const a=Date.parse(i.ended_at),o=Number(e.attributes.mixing_minutes_left);return Number.isFinite(a)&&Number.isFinite(o)?{time:ti(a),minutes:Math.max(Math.ceil(o),0),paused:!0===e.attributes.mixing_paused}:null}_renderPill(t,e){var i,a,o;const s=this._lang,n=Vt(s,t),r=this._detail===t,l=()=>this._toggleDetail(t),d="idle"===e.kind||"last"===e.kind?this._mixing(t):null;if(d){const e=d.paused?"pill_paused":d.minutes>0?"pill_mixing":"pill_settle";return Y`<button class="chip pill mixing ${t}" aria-expanded=${r} @click=${l}>
        <span class="swatch ${t}"></span>${Vt(s,e,{product:n,time:d.time,minutes:d.minutes})}
      </button>`}if("idle"===e.kind)return J;const h=null!==(a=null===(i=e.sensor)||void 0===i?void 0:i.attributes)&&void 0!==a?a:{};if("no_flow"===e.kind)return Y`<button class="chip pill bad ${t}" aria-expanded=${r} @click=${l}>
        ${this._alarmIcon()}${Vt(s,"dose_no_flow")} · ${n}
      </button>`;if("priming"===e.kind){const e=null!==(o=h.priming)&&void 0!==o?o:{};return Y`<button class="chip pill dose priming ${t}" aria-expanded=${r} @click=${l}>
        <span class="dot"></span>${Vt(s,"prime_progress",{product:n.toLowerCase(),done:Gt(s,Number(e.volume_ml)||0,0),target:Gt(s,Number(e.target_ml)||0,0)})}
      </button>`}if("last"===e.kind){const i=e.last,a=this._response(t,i.response);return Y`<button class="chip pill last ${t}" aria-expanded=${r} @click=${l}>
        ${Vt(s,"dose_last",{product:n.toLowerCase(),volume:this._amount(Number(i.volume_ml)||0),time:ti(Date.parse(i.ended_at))})}${a?Y` · <b>${a}</b>`:J}
      </button>`}const c=Number(h.volume_ml),p=Number(h.target_ml),u=Number(h.remaining_minutes);let _=n;return e.sensor&&null!=h.volume_ml&&Number.isFinite(c)&&(_=null!=h.target_ml&&Number.isFinite(p)&&p>0?Vt(s,"dose_progress",{product:n,done:Gt(s,c,0),target:Gt(s,p,0)}):Vt(s,"dose_volume",{product:n,done:Gt(s,c,0)}),null!=h.remaining_minutes&&Number.isFinite(u)&&(_+=` · ${Vt(s,"dose_minutes",{minutes:Math.max(Math.ceil(u),0)})}`)),Y`<button class="chip pill dose ${t}" aria-expanded=${r} @click=${l}>
      <span class="dot"></span>${_}
    </button>`}_renderDetail(t,e){var i,a,o,s,n;if(this._detail!==t||"idle"===e.kind)return J;const r=this._lang;if("priming"===e.kind){const o=Date.parse(null===(a=null===(i=e.sensor)||void 0===i?void 0:i.attributes.priming)||void 0===a?void 0:a.started_at);return Y`<div class="dose-detail ${t}">
        <b>${Vt(r,t)}</b>
        <span>${Vt(r,"prime_note")}</span>
        ${Number.isFinite(o)?Y`<span><i>${Vt(r,"dose_started")}</i> ${ti(o)}</span>`:J}
      </div>`}const l="last"===e.kind?e.last:null!==(s=null===(o=e.sensor)||void 0===o?void 0:o.attributes)&&void 0!==s?s:{},d=(t,e)=>{if("string"!=typeof e||!e)return null;const i=`${t}_${e}`,a=Vt(r,i);return a===i?e:a},h=d("origin",l.origin),c=d("mode",null===(n=e.sensor)||void 0===n?void 0:n.attributes.mode),p=Date.parse(l.started_at),u=Date.parse(l.ended_at),_=[];return h&&_.push([Vt(r,"dose_origin"),h]),Number.isFinite(p)&&_.push([Vt(r,"dose_started"),ti(p)]),"last"===e.kind&&Number.isFinite(u)&&_.push([Vt(r,"dose_ended"),ti(u)]),c&&"last"!==e.kind&&_.push([Vt(r,"dose_mode"),c]),_.length?Y`<div class="dose-detail ${t}">
      <b>${Vt(r,t)}</b>
      ${_.map(([t,e])=>Y`<span><i>${t}</i> ${e}</span>`)}
    </div>`:J}_dayOf(t){const e=this._lang,i=t=>new Date(t.getFullYear(),t.getMonth(),t.getDate()).getTime(),a=Math.round((i(t)-i(new Date))/Ze);return a<=0?Vt(e,"weather_today"):1===a?Vt(e,"weather_tomorrow"):t.toLocaleDateString("es"===e?"es-ES":"en-GB",{weekday:"long"})}_weatherWhen(t,e){const i=this._lang,a=new Date(String(t)),o=new Date(String(e));if(Number.isNaN(a.getTime())||Number.isNaN(o.getTime()))return"";const s=(t,e)=>t.toDateString()===e.toDateString(),n=new Date;return a.getTime()<=n.getTime()?s(o,n)?Vt(i,"weather_until",{day:Vt(i,"weather_today"),time:this._clock(o)}):Vt(i,"weather_until_day",{day:this._dayOf(o),time:this._clock(o)}):s(a,o)?`${this._dayOf(a)} ${this._clock(a)}–${this._clock(o)}`:`${this._dayOf(a)} ${this._clock(a)} – ${this._dayOf(o)} ${this._clock(o)}`}_alertLine(t){const e=this._lang,i=Ke.includes(t.kind)?t.kind:"other";return Vt(e,"weather_alert_line",{level:Vt(e,`alert_level_${Xe.includes(t.level)?t.level:"yellow"}`),kind:Vt(e,`alert_kind_${i}`),when:this._weatherWhen(t.start,t.end)})}_episodeLine(t){var e;const i=this._lang;let a=`${Ve.includes(t.kind)?Vt(i,`episode_kind_${t.kind}`):String(null!==(e=t.kind)&&void 0!==e?e:"")}: ${this._weatherWhen(t.start,t.end)}`;if(t.adjusts){const e=Number(t.extra_hours);a+=` · ${Vt(i,"weather_plan_adjusted")}`,Number.isFinite(e)&&e>0&&(a+=` (${Vt(i,"weather_plan_hours",{hours:Gt(i,e,e%1?1:0)})})`)}return a}_leafWindLine(t){const e=t.leaf_wind;if(!e||"object"!=typeof e)return"";const i=new Date(String(e.start));return Number.isNaN(i.getTime())?"":Vt(this._lang,!0===e.cleaner?"weather_leaf_wind_cleaner":"weather_leaf_wind",{day:this._dayOf(i)})}_weatherNotes(t){const e=this._lang,i=[],a=Array.isArray(t.sources_failing)?t.sources_failing:[];for(const t of a){const a=Ye.includes(null==t?void 0:t.source)?t.source:null;if(!a)continue;const o=Qe.includes(t.reason)?t.reason:"no_answer";i.push(Vt(e,"weather_source_failing",{source:Vt(e,`weather_source_${a}`),reason:Vt(e,`weather_reason_${o}`)}))}const o=new Date(String(t.aemet_key_expires)),s=Math.ceil((o.getTime()-Date.now())/Ze);return!0===t.aemet_key_notice&&Number.isFinite(s)&&s>0&&i.push(Vt(e,1===s?"weather_key_expires_one":"weather_key_expires",{days:s})),i}_renderWeatherSection(){var t,e,i;const a=this._weatherMode(),o=this.eid("weather_risk"),s=o?null===(t=this.hass)||void 0===t?void 0:t.states[o]:void 0;if("off"===a||!s||"unavailable"===s.state)return J;const n=this._lang,r=s.attributes,l=Array.isArray(r.active_alerts)?r.active_alerts:[],d=r.next_episode&&"object"==typeof r.next_episode?r.next_episode:null,h=this._weatherNotes(r),c=this._leafWindLine(r),p=void 0===r.next_episode&&"string"==typeof r.summary?r.summary:"";let u="",_="accent",m=We.cloudy;if(l.length){const t=l[0];u=this._alertLine(t),_=`alert-${Xe.includes(t.level)?t.level:"yellow"}`,m=We[null!==(e=Ie[t.kind])&&void 0!==e?e:"cloudy"]}else d?(u=this._episodeLine(d),_="high"===d.level?"bad":"medium"===d.level?"warn":"accent",m=We[null!==(i=Ie[d.kind])&&void 0!==i?i:"cloudy"]):p?(u=p,_="high"===s.state?"warn":"accent"):c&&(u=c,m=We.windy);c&&u!==c&&h.unshift(c);const g=!u;if(g&&!h.length&&"always"!==a)return J;g&&(u=h.length?h[0]:Vt(n,"weather_none"));const f=g&&h.length?h.slice(1):h,b=this._weatherOpen;return Y`<div class="panel wx ${b?"open":""}">
      <button
        class="wx-head"
        aria-expanded=${b?"true":"false"}
        title=${u}
        @click=${()=>{this._weatherOpen=!this._weatherOpen}}
      >
        <span class="chip ${g?"":_}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${m} /></svg>${Vt(n,"weather_title")}
        </span>
        <span class="wx-line">${u}</span>
        <svg class="wx-more" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>
      </button>
      ${f.map(t=>Y`<div class="wx-note">${t}</div>`)}
      ${b?this._renderWeatherDetail(r,u):J}
    </div>`}_renderWeatherDetail(t,e){var i,a;const o=this._lang,s=Array.isArray(t.alerts)?t.alerts:[],n=Array.isArray(t.episodes)?t.episodes:[],r=null!==(i=t.adjustments)&&void 0!==i?i:{},l=[],d=Number(r.extra_hours);Number.isFinite(d)&&d>0&&l.push(Vt(o,"weather_do_hours",{hours:Gt(o,d,d%1?1:0)}));const h=Number(r.chlorine_setpoint);null!=r.chlorine_setpoint&&Number.isFinite(h)&&l.push(Vt(o,"weather_do_chlorine",{value:Gt(o,h,0)})),!0===r.dosing_paused&&l.push(Vt(o,"weather_do_dosing")),!0===r.storm_stop&&l.push(Vt(o,"weather_do_storm")),!0===r.frost_ahead&&l.push(Vt(o,"weather_do_frost"));const c=null!==(a=t.sources)&&void 0!==a?a:{},p=Array.isArray(t.sources_failing)?t.sources_failing:[],u=Ye.filter(t=>{var e;return null===(e=c[t])||void 0===e?void 0:e.configured}).map(t=>{const e=p.find(e=>(null==e?void 0:e.source)===t),i=e&&Qe.includes(e.reason)?e.reason:"no_answer";return{name:Vt(o,`weather_source_${t}`),ok:!e,text:Vt(o,e?`weather_reason_${i}`:"weather_source_ok")}}),_=this._weatherNotes(t),m=this._leafWindLine(t);return m&&m!==e&&_.unshift(m),Y`<div class="wx-detail">
      <p class="wx-full">${e}</p>
      ${s.length?Y`<div class="wx-title">${Vt(o,"weather_detail_alerts")}</div>
            <ul>
              ${s.map(t=>Y`<li>
                    <span class="wx-dot alert-${Xe.includes(t.level)?t.level:"yellow"}"></span>
                    ${this._alertLine(t)}${t.area?Y` <span class="muted">· ${t.area}</span>`:J}
                  </li>`)}
            </ul>`:J}
      ${n.length?Y`<div class="wx-title">${Vt(o,"weather_detail_episodes")}</div>
            <ul>
              ${n.map(t=>Y`<li>
                    <span class="wx-dot level-${t.level}"></span>
                    <b>${t.reason||this._episodeLine(t)}</b>
                    ${Array.isArray(t.plan)&&t.plan.length?Y`<span class="wx-plan">${t.plan.join(" ")}</span>`:J}
                  </li>`)}
            </ul>`:J}
      <div class="wx-title">${Vt(o,"weather_detail_doing")}</div>
      <p>${l.length?l.join(" · "):Vt(o,"weather_do_nothing")}</p>
      ${u.length?Y`<div class="wx-title">${Vt(o,"weather_detail_sources")}</div>
            <ul class="wx-sources">
              ${u.map(t=>Y`<li class=${t.ok?"":"failing"}>
                    <span class="wx-dot ${t.ok?"ok":"level-high"}"></span>${t.name}: ${t.text}
                  </li>`)}
            </ul>`:J}
      ${_.map(t=>Y`<p class="wx-note">${t}</p>`)}
    </div>`}_renderWeather(){var t,e;if(!this._show("show_weather"))return J;const i=this._lang,a=this._pool,o=this.eid("air_temperature")?this.value("air_temperature"):wt(this.hass,a.sources.air_temperature),s=this.value("uv_index"),n=null===(t=vt(this.hass,a.sources.weather))||void 0===t?void 0:t.state,r=n?We[null!==(e=Je[n])&&void 0!==e?e:n]:void 0;if(null===o&&null===s&&!r)return J;const l=[];return null!==o&&l.push(Y`<span>${Vt(i,"air")} ${Gt(i,o,1)} °C</span>`),null!==s&&l.push(Y`<span>${Vt(i,"uv")} ${Gt(i,s,s%1?1:0)}</span>`),Y`<div class="weather">
      ${r?Y`<svg viewBox="0 0 24 24" aria-hidden="true"><path d=${r} /></svg>`:J}
      ${l.map((t,e)=>e?Y` <span class="sep">·</span> ${t}`:t)}
    </div>`}_renderPool(){const t=this.hass,e=this._lang,i=this._pool,a=this.entity("water_temperature");let o=this.value("water_temperature");const s=!0===(null==a?void 0:a.attributes.stale),n=this.on("pump_running");let r=!1,l=null,d=!1;const h=this._validIn(i.settings.temperature_min_run);if(null===o){const a=wt(t,i.sources.water_temperature);null!==a?(o=a,r=!0,l=null!=h?h:Vt(e,!0===n?"not_validated":"no_flow")):l=h}else{const t=this._age(null==a?void 0:a.attributes.measured_at);null!==h&&(s||null!==t&&t>Te)?l=h:null!==t&&t>Te?(l=this._ago(t),d=s):s&&(l=Vt(e,"stale"),d=!0)}const c={acid:this._dose("acid"),chlorine:this._dose("chlorine")},p=this._animation();this._dosing="off"!==p.level&&Re.some(t=>"dosing"===c[t].kind||"no_flow"===c[t].kind),this._animating=this._dosing&&!p.still;const[u,_,m]=function(t){const e=null!=t?t:24,i=Math.min(Math.max((e-12)/20,0),1),a=214-44*i;return[`hsl(${a} 92% ${62+6*i}%)`,`hsl(${a+4} 88% ${42+6*i}%)`,`hsl(${a+10} 85% ${20+6*i}%)`]}(o),g=!0===this.on("boost_active"),f=this._boostHours(),b=this._boostLeft(),v=Vt(e,!0===n?"pump_on":!1===n?"pump_off":"pump_unknown"),w=Y`<svg class="fan ${n?"spin":""}" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm.500-9c4.500 0 4.600 3.600 2.200 4.800-1 .500-1.400 1.600-1.600 2.500.400.200.800.500 1.100.900 3.700-2 7.700-1.200 7.700 2.300 0 4.500-3.600 4.600-4.800 2.200-.500-1-1.600-1.400-2.500-1.600-.200.400-.500.800-.900 1.100 2 3.700 1.200 7.700-2.300 7.700-4.500 0-4.600-3.600-2.200-4.800 1-.500 1.400-1.600 1.600-2.500-.400-.200-.800-.500-1.100-.900-3.700 2-7.700 1.200-7.700-2.300 0-4.500 3.600-4.600 4.800-2.200.500 1 1.600 1.400 2.500 1.600.200-.400.500-.800.900-1.100-2-3.700-1.200-7.700 2.300-7.700z"
      />
    </svg>`;return Y`<div
      class="pool ${n?"running":""}"
      style="--pw-water-light:${u};--pw-water-mid:${_};--pw-water-deep:${m}"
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
        <g class="wave w1"><path d=${ii[0]} fill="var(--pw-water-light)" opacity="0.35" /></g>
        <g class="wave w2"><path d=${ii[1]} fill="var(--pw-water-mid)" opacity="0.7" /></g>
        <g class="wave w3"><path d=${ii[2]} fill="url(#pw-depth)" /></g>
        <g class="caustics">
          <ellipse cx="90" cy="118" rx="60" ry="7" fill="url(#pw-glint)" opacity="0.5" />
          <ellipse cx="250" cy="140" rx="80" ry="8" fill="url(#pw-glint)" opacity="0.35" />
          <ellipse cx="340" cy="104" rx="46" ry="5" fill="url(#pw-glint)" opacity="0.4" />
        </g>
        <g class="jet">
          <rect x="390" y="88" width="14" height="14" rx="4" fill="rgba(255,255,255,0.75)" />
          <rect x="386" y="91" width="6" height="8" rx="2" fill="rgba(255,255,255,0.9)" />
          ${[0,1,2].map(t=>Q`<rect class="streak s${t}" x="344" y=${90+4.5*t} width="38" height="1.600" rx="0.800" fill="#fff" />`)}
        </g>
        ${Re.map(t=>this._renderDoser(t,c[t],p.level))}
      </svg>
      <div class="pool-overlay">
        <div class="temps">
          <div class="water-temp ${r?"raw":""}">
            <span class="big">${Gt(e,o,1)}</span><span class="unit">°C</span>
          </div>
          <div class="on-water">
            <div class="sub">
              ${Vt(e,"water")}${l?Y` · <span class=${d?"warn-text":"note-text"}>${l}</span>`:J}
            </div>
            ${this._renderWeather()}
          </div>
        </div>
        <div class="pool-bottom">
          ${Re.map(t=>this._renderDetail(t,c[t]))}
          <div class="pool-actions">
            ${this._pumpAction()?Y`<button
                  type="button"
                  class="chip ${n?"accent":""} pump-chip"
                  aria-haspopup="dialog"
                  aria-expanded=${null!==this._pump}
                  @click=${this._togglePump}
                >
                  ${w}${v}
                </button>`:Y`<span class="chip ${n?"accent":""} pump-chip">${w}${v}</span>`}
            ${this._renderSuctionChip()}
            ${Re.map(t=>this._renderPill(t,c[t]))}
            <button
              class="boost ${g?"active":""}"
              @click=${this._toggleBoost}
              ?disabled=${!this.eid(g?"cancel_boost":"boost")}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M13 2 4.500 13.500H11L10 22l8.500-11.500H12L13 2z" />
              </svg>
              <span>
                ${g?Vt(e,"boost_cancel"):null!==f?Vt(e,"boost_start",{hours:f}):Vt(e,"boost")}
                ${g&&b?Y`<small>${Vt(e,"boost_left",{time:b})}</small>`:J}
              </span>
            </button>
          </div>
        </div>
        ${this._renderPumpDialog(v)} ${this._renderSuctionDialog()}
      </div>
    </div>`}_age(t){const e="string"==typeof t?Date.parse(t):NaN;return Number.isFinite(e)?Math.max(Date.now()-e,0):null}_ago(t){const e=Math.floor(t/Le);return e>=72?Vt(this._lang,"ago_days",{days:Math.floor(e/24)}):Vt(this._lang,"ago_hours",{hours:e})}_validIn(t){var e;if(!t||!0!==this.on("pump_running"))return null;const i=this._age(null===(e=this.entity("pump_running"))||void 0===e?void 0:e.attributes.since);if(null===i)return null;const a=Math.ceil(t-i/6e4);return a>0?Vt(this._lang,"valid_in",{minutes:a}):null}_renderDoser(t,e,i){if("off"===i||!this._hasPump(t))return J;const a="dosing"===e.kind||"no_flow"===e.kind,o="dosing"===e.kind,s=Ue[t],n=26;return Q`<g class="dosing ${t} ${a?"on":""} ${o?"flow":""}">
      ${"full"===i?Q`<g class="doser">
            <path class="tube" d="M${s.x} ${34} V${s.y-9} Q${s.x} ${s.y} ${s.x+9} ${s.y} H${388}" />
            <rect class="trail" x=${318} y=${s.y-1.3} width="70" height="2.600" rx="1.300" />
            ${Be.map(t=>Q`<circle class="drop d${t}" cx=${s.x} cy=${36} r="1.600" />`)}
            <circle class="halo" cx=${s.x} cy=${n} r="11" />
            <circle class="head" cx=${s.x} cy=${n} r="8" />
            <g class="rotor" style="transform-origin:${s.x}px ${n}px">
              ${[0,120,240].map(t=>{const[e,i]=ai(s.x,n,4.6,t);return Q`<circle class="roller" cx=${e.toFixed(2)} cy=${i.toFixed(2)} r="1.900" />`})}
            </g>
          </g>`:J}
      <g class="bubbles">
        ${Oe.map(t=>Q`<circle class="bubble b${t}" cx=${s.bubbles+7*t%16-8} cy="104" r=${1.6+t%3*.9} />`)}
      </g>
    </g>`}_toggleBoost(){if(!this.hass)return;const t=!0===this.on("boost_active"),e=this.eid(t?"cancel_boost":"boost");e&&this.hass.callService("button","press",{entity_id:e})}_renderGauge(t,e){var i,a,o,s,n,r,l;const d=this._lang,h=null===(i=this._pool)||void 0===i?void 0:i.settings[t],c=this.entity(t);let p=this.value(t);const u="ph"===t?2:0,_=!1!==(null==c?void 0:c.attributes.valid_now);let m=!1,g=null;if(null===p||!_){const e=this.eid(t),i=e?null===(s=null===(o=null===(a=this.hass)||void 0===a?void 0:a.states[e])||void 0===o?void 0:o.attributes)||void 0===s?void 0:s.waiting_reason:void 0,h=null!==(r=this._validIn(null===(n=this._pool)||void 0===n?void 0:n.settings.min_flow_minutes))&&void 0!==r?r:"reading_settling"===i?Vt(d,"reading_settling"):null;if(null===p){const e=wt(this.hass,null===(l=this._pool)||void 0===l?void 0:l.sources[t]);null!==e?(p=e,m=!0,g=null!=h?h:Vt(d,!0===this.on("pump_running")?"not_validated":"no_flow")):g=h}else{const t=this._age(null==c?void 0:c.attributes.measured_at);g=null!=h?h:null!==t&&t>Te?this._ago(t):null}}const f="ph"===t?this._history.ph:this._history.orp,b=60,v=58;let w=J,y=J,x=J,k="none";if(h){const t=.08*(h.alarm_high-h.alarm_low),e=h.alarm_low-t,i=h.alarm_high+t,a=t=>150+240*Math.min(Math.max((t-e)/(i-e),0),1);w=Q`<path class="band" d=${oi(b,v,46,a(h.band_low),a(h.band_high))} />`;const[o,s]=ai(b,v,38,a(h.setpoint)),[n,r]=ai(b,v,54,a(h.setpoint));if(x=Q`<line class="setpoint" x1=${o} y1=${s} x2=${n} y2=${r} />`,null!==p){m||(k=p<h.alarm_low||p>h.alarm_high?"bad":p<h.band_low||p>h.band_high?"warn":"ok");const[t,e]=ai(b,v,46,a(p));y=Q`<circle class="marker-glow" cx=${t} cy=${e} r="9" /><circle class="marker" cx=${t} cy=${e} r="5" />`}}let $=J;if(null!==p&&!m&&f.length>1){const e=zt(f,Date.now()-Le);if(e){const i=p-e.v,a="ph"===t?.03:5;$=Y`<span class="trend" title="1 h">
          <svg viewBox="0 0 24 24" style="transform:rotate(${i>a?-40:i<-a?40:0}deg)" aria-hidden="true">
            <path d="M4 12h14m-5-6 6 6-6 6" />
          </svg>
          ${i>0?"+":i<0?"−":"±"}${Gt(d,Math.abs(i),u)}
        </span>`}}let A=this.stateText(`${e}_status`);const M=this._mixing(e);if(M){A=Vt(d,M.paused?"mixing_paused":M.minutes>0?"mixing_wait":"mixing_settle",{time:M.time,minutes:M.minutes})}const S=!0===this.on(`${e}_blocked`),z=!0===this.on(`${t}_alarm`),P=z||"bad"===k,E="resting_settled"===(null==c?void 0:c.attributes.phase)&&!1===(null==c?void 0:c.attributes.estimated);return Y`<div class="panel gauge ${e} ${k} ${_||E?"":"invalid"} ${m?"raw":""}">
      <div class="gauge-top">
        <span class="gauge-name">
          <span class="label">${Vt(d,t)}</span>${P?this._alarmIcon():J}
        </span>
        ${g?Y`<span class="flag">${g}</span>`:$}
      </div>
      <svg class="dial" viewBox="0 0 120 92" aria-hidden="true">
        <path class="track" d=${oi(b,v,46,150,390)} />
        ${w}${x}${y}
        <text class="reading" x=${b} y=${64} text-anchor="middle">${Gt(d,p,u)}</text>
        <text class="reading-unit" x=${b} y=${80} text-anchor="middle">
          ${"orp"===t?"mV":h?`${Vt(d,"setpoint")} ${Gt(d,h.setpoint,1)}`:""}
        </text>
      </svg>
      ${m?J:this._renderCorrection(t)}
      ${this._show("show_sparklines")?this._renderSparkline(f,h):J}
      <div class="gauge-status ${S||z?"bad-text":""}">
        ${S||z?this._alarmIcon():Y`<span class="swatch ${e}"></span>`}
        <span class=${M&&!S?"wrap":"ellipsis"}
          >${Vt(d,e)}: ${S?Vt(d,"blocked"):null!=A?A:"—"}</span
        >
      </div>
      ${this._renderManual(e)}
    </div>`}_signed(t,e){return`${t>0?"+":t<0?"−":"±"}${Gt(this._lang,Math.abs(t),e)}`}_renderCorrection(t){var e;const i=null===(e=this.entity(t))||void 0===e?void 0:e.attributes;if(!i||!i.offset_mode||"off"===i.offset_mode)return J;const a=this._lang,o="ph"===t?2:0,s="number"==typeof i.raw?i.raw:null,n=Number(i.flow_offset)||0,r=!0===i.estimated,l=[];if(r){const t=i.estimated_reason;"pump_started"!==t&&"pump_stopped"!==t||l.push(Vt(a,"pump_started"===t?"pump_just_started":"pump_just_stopped"))}return null!==s&&l.push(Vt(a,"probe_reads",{value:Gt(a,s,o)})),r||(i.offset_problem?l.push(Vt(a,"correction_not_applied")):"running_settled"===i.phase&&0!==n?l.push(Vt(a,"correction",{value:this._signed(-n,o)})):"resting_settled"===i.phase&&l.push(Vt(a,"at_rest"))),r||l.length?Y`<div class="correction ${r?"estimated":""}" data-probe=${t}>
      ${r?Y`<b class="estimate">${Vt(a,"estimated")}</b>`:J}
      <span>${l.join(" · ")}</span>
    </div>`:J}_offsetText(t){var e;const i=null===(e=this.entity(t))||void 0===e?void 0:e.attributes,a=null==i?void 0:i.offset_mode;if(!i||!a||"off"===a)return J;const o=this._lang,s="ph"===t?2:0,n=[Vt(o,"manual"===a?"offset_manual":"offset_auto")],r=Number(i.offset_samples)||0,l="number"==typeof i.offset_kit?i.offset_kit:null;if("kit"===i.offset_source?n.push(Vt(o,"offset_from_kit",{count:Number(i.offset_kit_days)||0})):null!==l&&n.push(Vt(o,"offset_kit_would",{value:this._signed(l,s)})),"auto"===a&&"kit"!==i.offset_source){n.push(Vt(o,1===r?"offset_sample":"offset_samples",{count:r})),"number"==typeof i.offset_spread&&r>1&&n.push(Vt(o,"offset_spread",{value:Gt(o,i.offset_spread,s)}));const t="string"==typeof i.offset_learned_at?new Date(i.offset_learned_at):null;t&&!Number.isNaN(t.getTime())&&n.push(Vt(o,"offset_last",{date:t.toLocaleDateString("es"===o?"es-ES":"en-GB",{day:"numeric",month:"short"})}))}const d=`${Vt(o,"pump_offset",{value:`${this._signed(Number(i.flow_offset)||0,s)}${"orp"===t?" mV":""}`})} (${n.join(", ")})`;return i.offset_problem?Y`<span class="warn-text" data-offset=${t}> · ${d} · ${Vt(o,"correction_not_applied")}</span>`:Y`<span class="muted" data-offset=${t}> · ${d}</span>`}_renderManual(t){var e;if(this._hasPump(t))return J;const i=this._lang,a=Vt(i,t).toLowerCase(),o=this.entity(`${t}_suggested_dose`),s="g"===(null!==(e=null==o?void 0:o.attributes.unit)&&void 0!==e?e:null==o?void 0:o.attributes.unit_of_measurement)?"g":"mL",n=this.value(`${t}_suggested_dose`),r=Number(null==o?void 0:o.attributes.add_now);let l=J;null!==n&&n>0?l=Y`<div class="suggest" title=${(null==o?void 0:o.attributes.safety_note)||""}>
        <b>${Vt(i,"suggest_add",{amount:this._amount(n,s,500),product:a})}</b>
        ${Number.isFinite(r)&&r>0?Y`<small>${Vt(i,"suggest_half",{amount:this._amount(r,s,500)})}</small>`:J}
      </div>`:null!==n&&(l=Y`<div class="suggest"><small>${Vt(i,"suggest_none",{product:a})}</small></div>`);const d=this._logging===t;return Y`<div class="manual ${t}">
      ${l}
      ${d?Y`<form class="log" @submit=${e=>this._submitLog(e,t)}>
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
            ${this._logError?Y`<span class="bad-text small">${Vt(i,"log_failed")}</span>`:J}
          </form>`:Y`<button
            class="small-button"
            @click=${()=>this._openLog(t,null!==n&&n>0?n:null)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z" /></svg>
            ${Vt(i,"log_dose")}
          </button>`}
    </div>`}_openLog(t,e){this._logging=t,this._logError=!1,this._logValue=null!==e?String(Math.round(e)):""}_submitLog(t,e){t.preventDefault();const i=Number(this._logValue.replace(",","."));this.hass&&this._pool&&Number.isFinite(i)&&!(i<=0)&&(this._logError=!1,this.hass.callService("poolwise","log_manual_dose",{config_entry_id:this._pool.entry_id,product:e,volume:i}).then(()=>{this._logging===e&&(this._logging=null)}).catch(()=>{this._logError=!0}))}_renderSparkline(t,e){const i=200,a=34;if(t.length<2)return Y`<svg class="spark" viewBox="0 0 ${i} ${a}" preserveAspectRatio="none"></svg>`;const o=Date.now(),s=o-24*Le;let n=Math.min(...t.map(t=>t.v)),r=Math.max(...t.map(t=>t.v));e&&(n=Math.min(n,e.band_low),r=Math.max(r,e.band_high));const l=.12*(r-n)||1;n-=l,r+=l;const d=t=>(t-s)/(o-s)*i,h=t=>a-(t-n)/(r-n)*a,c=t.map((t,e)=>`${e?"L":"M"}${d(t.t).toFixed(1)} ${h(t.v).toFixed(1)}`).join(" "),p=`${c} L${d(t[t.length-1].t).toFixed(1)} 34 L${d(t[0].t).toFixed(1)} 34 Z`;return Y`<svg class="spark" viewBox="0 0 ${i} ${a}" preserveAspectRatio="none" aria-hidden="true">
      ${e?Q`<rect class="spark-band" x="0" width=${i} y=${h(e.band_high)} height=${Math.max(h(e.band_low)-h(e.band_high),0)} />`:J}
      <path class="spark-area" d=${p} />
      <path class="spark-line" d=${c} />
    </svg>`}_planSlots(){var t,e;const i=null===(e=vt(this.hass,null===(t=this._pool)||void 0===t?void 0:t.sources.plan))||void 0===e?void 0:e.attributes.plan;if(!Array.isArray(i))return[];const a=[];for(const t of i){const e=Date.parse(null==t?void 0:t.start),i=Number(null==t?void 0:t.hours);!Number.isFinite(e)||!Number.isFinite(i)||i<=0||a.push({start:e,end:e+i*Le,grid:!0===t.grid})}return a}_renderTimeline(){var t;const e=this._lang,i=this._pool,a=Date.now(),o=Et(i.settings.day_start,0),s=function(t,e){const i=new Date(t-36e5*e);return i.setHours(0,0,0,0),i.getTime()+36e5*e}(a,o),n=s+24*Le,r=t=>Math.min(Math.max((t-s)/(n-s)*100,0),100),l=this.value("filtered_hours_today"),d=this.value("guaranteed_hours"),h=this.value("maximum_hours"),c=null===(t=this.entity("filtration_deadline"))||void 0===t?void 0:t.state;let p=c?Date.parse(c):NaN;Number.isFinite(p)||(p=s+(Et(i.settings.deadline,17)-o+24)%24*Le);const u=!0===this.on("pump_running"),_=this._history.pump.map(t=>({start:Math.max(t.start,s),end:Math.min(t.end>=this._history.at&&u?a:t.end,a)})).filter(t=>t.end>t.start),m=this._planSlots().filter(t=>t.end>a&&t.start<n),g=Math.max((null!=d?d:0)-(null!=l?l:0),0);let f=null;if(!m.length&&g>.05){const t=Math.max(a,Math.min(p,n)-g*Le);f={start:t,end:Math.min(t+g*Le,n)}}const b=(t,e)=>Q`<rect class=${e} x=${10*r(t.start)} y="0" width=${Math.max(10*(r(t.end)-r(t.start)),1.5)} height="30" rx="2" />`,v=m.some(t=>!t.grid),w=m.some(t=>t.grid);return Y`<div class="panel timeline">
      <div class="row-head">
        <span class="label">${Vt(e,"filtration")}</span>
        <span class="hours">
          <b>${Vt(e,"hours_of",{done:Gt(e,l,1),target:Gt(e,d,1)})}</b>
          ${null!==h?Y`<span class="muted"> · ${Vt(e,"hours_max",{max:Gt(e,h,1)})}</span>`:J}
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
          ${f?b(f,"slot pending"):J}
          ${_.map(t=>b(t,"slot done"))}
        </svg>
        ${p>=s&&p<=n?Y`<div class="mark deadline" style="left:${r(p)}%" title=${Vt(e,"deadline")}>
              <span></span>
            </div>`:J}
        <div class="mark now" style="left:${r(a)}%"><span></span></div>
      </div>
      <div class="ticks">
        ${[0,6,12,18,24].map(t=>{const e=(Math.round(o)+t)%24;return Y`<span style="left:${t/24*100}%">${String(e).padStart(2,"0")}</span>`})}
      </div>
      <div class="legend">
        <span><i class="key done"></i>${Vt(e,"done")}</span>
        ${v?Y`<span><i class="key solar"></i>${Vt(e,"solar")}</span>`:J}
        ${w?Y`<span><i class="key grid"></i>${Vt(e,"grid")}</span>`:J}
        ${f?Y`<span><i class="key pending"></i>${Vt(e,"pending")}</span>`:J}
        <span><i class="key deadline"></i>${Vt(e,"deadline")}
          ${new Date(p).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"})}</span>
      </div>
      ${this._renderWhy()}
    </div>`}_renderWhy(){var t,e,i;const a=this._lang,o=null!==(e=null===(t=this.entity("guaranteed_hours"))||void 0===t?void 0:t.attributes)&&void 0!==e?e:{};if("manual"===o.mode){const t=Number(o.forced_hours),e=Number.isFinite(t)?t:null!==(i=this.value("guaranteed_hours"))&&void 0!==i?i:0,s=Gt(a,e,Number.isInteger(e)?0:1),n="string"==typeof o.forced_until?Date.parse(o.forced_until):NaN,r=Number.isFinite(n)?Vt(a,"manual_until",{hours:s,date:new Date(n).toLocaleString(a,{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})}):Vt(a,"manual_until_changed",{hours:s});return Y`<div class="why forced">
        <span class="manual-chip">${Vt(a,"manual_mode")}</span><span>${r}</span>
      </div>`}const s="string"==typeof o.summary?o.summary:"";return s?Y`<div class="why"><span>${s}</span></div>`:J}_renderBottles(){const t=Re.filter(t=>this._hasBottle(t));return t.length?Y`<div class="bottles ${1===t.length?"single":""}">
        ${t.map(t=>this._renderBottle(t))}
      </div>
      ${this._renderPrimeDialog()}`:J}_canPrime(t){const e=this.entity(`${t}_dose`);return this._hasPump(t)&&void 0!==e&&"priming"in e.attributes}_openPrime(t){this._primeError=null,this._prime=this._prime===t?null:t}_confirmPrime(){const t=this._prime;this.hass&&t&&(this._primeError=null,Promise.resolve(this.hass.callService("poolwise","prime",{product:t,confirm:!0})).then(()=>{this._prime===t&&(this._prime=null)}).catch(t=>{this._primeError=(null==t?void 0:t.message)||Vt(this._lang,"pump_failed")}))}_stopPrime(){this.hass&&Promise.resolve(this.hass.callService("poolwise","cancel_prime",{})).catch(()=>{})}_renderPrimeDialog(){var t;const e=this._prime;if(!e||!this._canPrime(e))return J;const i=this._lang,a=null===(t=this._pool)||void 0===t?void 0:t.settings.prime,o=Vt(i,e).toLowerCase();return Y`<div class="panel prime-dialog ${e}" role="dialog" aria-label=${Vt(i,"prime_question",{product:o})}>
      <b>${Vt(i,"prime_question",{product:o})}</b>
      <p>${Vt(i,"prime_outlet")}</p>
      <p class="muted">
        ${a?Vt(i,"prime_limits",{volume:Gt(i,a.volume_ml,0),minutes:Gt(i,a.max_minutes,0)}):J}
        ${Vt(i,"prime_not_a_dose")}
      </p>
      ${this._primeError?Y`<p class="bad-text prime-failed">${this._alarmIcon()}${this._primeError}</p>`:J}
      <span class="task-actions">
        <button type="button" class="task-button" @click=${()=>this._prime=null}>
          ${Vt(i,"pump_back")}
        </button>
        <button type="button" class="task-button prime-confirm" @click=${this._confirmPrime}>
          ${Vt(i,"prime_confirm")}
        </button>
      </span>
    </div>`}_renderBottle(t){var e,i,a;const o=this._lang,s=this.value(`${t}_remaining_percent`),n=this.value(`${t}_remaining`),r=this.value(`${t}_days_remaining`),l=!0===this.on(`${t}_bottle_low`),d=null!==s&&s<=0,h=Math.min(Math.max(null!=s?s:0,0),100)/100*40+4,c=this.value(`${t}_dosed_today`),p=null!==(i=null===(e=this.entity(`${t}_remaining`))||void 0===e?void 0:e.attributes)&&void 0!==i?i:{},u="number"==typeof p.remaining_kg&&Number.isFinite(p.remaining_kg)?p.remaining_kg:null,_=Number(p.unconfirmed_ml),m=this.entity(`${t}_dose`),g="priming"===(null==m?void 0:m.state)?null!==(a=m.attributes.priming)&&void 0!==a?a:{}:null;return Y`<div class="panel bottle ${t} ${l?"low":""}">
      <svg viewBox="0 0 34 56" aria-hidden="true">
        <defs>
          <clipPath id="pw-bottle-${t}">
            <path d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
          </clipPath>
        </defs>
        <g clip-path="url(#pw-bottle-${t})">
          <rect class="bottle-bg" x="0" y="0" width="34" height="56" />
          <rect class="bottle-fill" x="0" y="12" width="34" height="44" style="transform:scaleY(${(h/44).toFixed(4)})" />
        </g>
        <path class="bottle-outline" d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
      </svg>
      <div class="bottle-text">
        <span class="label">${Vt(o,t)}</span>
        <span class="bottle-level">
          ${Gt(o,s,0)}<small> %</small>
          ${l?Y`<span class="chip ${d?"bad":"warn"} tiny">${Vt(o,d?"empty":"low")}</span>`:J}
        </span>
        <span class="muted small">
          ${null!==n?Y`${Gt(o,n/1e3,1)} L`:"—"}
          ${null!==u?Y` · ${Gt(o,u,1)} kg`:J}
          ${null!==r?Y` · <span class="nowrap">${Vt(o,"days_left",{days:Gt(o,r,0)})}</span>`:J}
        </span>
        ${null!==c&&c>0?Y`<span class="muted small">+${Gt(o,c,0)} mL</span>`:J}
        ${Number.isFinite(_)&&_>0?Y`<span class="unconfirmed bad-text small">
              ${this._alarmIcon()}${Vt(o,"bottle_unconfirmed",{amount:this._amount(_)})}
            </span>`:J}
        ${g?Y`<span class="prime-row small">
              <span class="priming-text">
                ${Vt(o,"prime_running",{done:Gt(o,Number(g.volume_ml)||0,0),target:Gt(o,Number(g.target_ml)||0,0)})}
              </span>
              <button type="button" class="task-button prime-button" @click=${this._stopPrime}>
                ${Vt(o,"prime_stop")}
              </button>
            </span>`:this._canPrime(t)?Y`<span class="prime-row small">
                <button
                  type="button"
                  class="task-button prime-button"
                  aria-expanded=${this._prime===t?"true":"false"}
                  @click=${()=>this._openPrime(t)}
                >
                  ${Vt(o,"prime")}
                </button>
              </span>`:J}
      </div>
    </div>`}_renderProbes(){var t,e,i;const a=this._lang,o=["ph","orp"].filter(t=>this.eid(`${t}_confidence`)||this.eid(`${t}_calibration_due`)),s=null!==(e=null===(t=this.entity("model_confidence"))||void 0===t?void 0:t.state)&&void 0!==e?e:null,n="high"===s?"confidence_high":"medium"===s?"confidence_medium":"low"===s?"confidence_low":"learning"===s?"model_learning":null;if(!o.length&&null===n)return J;const r=o.length>0&&Boolean(null===(i=this._pool)||void 0===i?void 0:i.kit_photo);return Y`<div class="panel probes">
      ${o.map(t=>{var e;const i=null===(e=this.entity(`${t}_confidence`))||void 0===e?void 0:e.state,o=this.value(`${t}_calibration_due`),s=this.value(`${t}_probe_life`),n="high"===i?"confidence_high":"medium"===i?"confidence_medium":"low"===i?"confidence_low":null;return Y`<div class="probe">
          <span class="chip ${"high"===i?"ok":"medium"===i?"warn":"low"===i?"bad":""}"><span class="dot"></span>${Vt(a,"ph"===t?"probe_ph":"probe_orp")}</span>
          <span class="probe-text">
            ${n?Vt(a,n):"—"}
            ${null!==o?Y`<span class="muted">
                  ·
                  ${o>=0?Vt(a,"recalibrate_in",{days:Gt(a,o,0)}):Y`<span class="warn-text">${Vt(a,"recalibrate_overdue",{days:Gt(a,-o,0)})}</span>`}
                </span>`:J}
            ${null!==s?Y`<span class="muted"> · ${Vt(a,"life_left",{percent:Gt(a,s,0)})}</span>`:J}
            ${this._healthText(t)}${this._offsetText(t)}
          </span>
        </div>`})}
      ${null!==n?Y`<div class="probe">
            <span class="chip accent"><span class="dot"></span>${Vt(a,"model")}</span>
            <span class="probe-text">${Vt(a,n)}</span>
          </div>`:J}
      ${o.length>0?Y`<div class="probe kit-row">
            ${r?this._renderKitButton():J}${this._renderManualButton()}
          </div>`:J}
    </div>`}_healthText(t){const e=this.entity(`${t}_health`);if(!e)return J;const i=this._lang;if(e.attributes.validating)return Y`<span class="muted"> · ${Vt(i,"validating")}</span>`;const a=e.state;return"good"===a||"fair"===a?Y`<span class="muted"> · ${Vt(i,"good"===a?"health_good":"health_fair")}</span>`:"worn"===a?!1===e.attributes.replace?Y`<span class="muted"> · ${Vt(i,"health_worn_kept")}</span>`:Y`<span class="warn-text"> · ${Vt(i,"health_worn")}</span>`:J}_renderTasks(){var t,e;const i=this._lang,a=this.entity("calibration_assistant"),o=a&&["prepare","settling","slow","rinse"].includes(a.state),s=Array.isArray(null===(t=this.entity("open_tasks"))||void 0===t?void 0:t.attributes.tasks)?this.entity("open_tasks").attributes.tasks:[],n=this._cleaning();if(!o&&!s.length&&!n)return J;const r=this.eid("tasks"),l=null==a?void 0:a.attributes.reading;return Y`<div class="panel probes tasks">
      ${n?this._renderCleaning(n):J}
      ${o?Y`<div class="probe care-row">
            <span class="chip accent"><span class="dot"></span>${Vt(i,"calib_title")}</span>
            <span class="probe-text">
              ${null!==(e=a.attributes.instructions)&&void 0!==e?e:""}
              ${"number"==typeof l?Y`<span class="muted"> · ${Vt(i,"calib_reading",{value:Gt(i,l,"ph"===a.attributes.probe?2:0)})}</span>`:J}
              <span class="task-actions">
                ${"slow"===a.state&&this.eid("calibration_wait")?Y`<button class="task-button" @click=${()=>this._press("calibration_wait")}>
                      ${Vt(i,"calib_wait")}
                    </button>`:J}
                ${"settling"!==a.state?Y`<button class="task-button" @click=${()=>this._press("calibration_next")}>
                      ${Vt(i,"slow"===a.state?"calib_anyway":"calib_next")}
                    </button>`:J}
                <button class="task-button" @click=${()=>this._press("calibration_cancel")}>
                  ${Vt(i,"calib_cancel")}
                </button>
              </span>
            </span>
          </div>`:J}
      ${s.length?Y`<div class="tasks-title">${Vt(i,"tasks_title")}</div>
            ${s.map(t=>{var e;return Y`<div class="probe care-row task">
                <span class="task-mark"><span class="dot"></span></span>
                <span class="probe-text task-body">
                  <span class="task-title">${t.title}</span>
                  ${this._taskDescription(t)?Y`<span class="task-description">${this._taskDescription(t)}</span>`:J}
                  ${"filter_question"===t.kind?Y`<span class="task-actions">
                        ${["filter_washed","basket_only","no"].map(t=>Y`<button
                            class="task-button filter-answer"
                            @click=${()=>this._answerFilter(t)}
                          >
                            ${Vt(i,qe[t])}
                          </button>`)}
                      </span>`:r||this._measureTask(t)||this._taskStarts(t,n).length?Y`<span class="task-actions">
                        ${this._kitTask(t)?this._renderKitButton():J}
                        ${this._measureTask(t)?this._renderManualButton():J}
                        ${this._taskStarts(t,n).map(t=>Y`<button class="task-button" @click=${()=>this._press(t)}>
                            ${Vt(i,t)}
                          </button>`)}
                        ${r?Y`<button class="task-button" @click=${()=>this._taskDone(r,t.uid)}>
                              ${Vt(i,null!==(e=He[t.kind])&&void 0!==e?e:"task_done")}
                            </button>`:J}
                        ${"confirm_mud"===t.kind?Y`<button class="task-button" @click=${()=>this._mudRain(!1)}>
                              ${Vt(i,"mud_no")}
                            </button>`:J}
                      </span>`:J}
                </span>
              </div>`})}`:J}
    </div>`}_taskDescription(t){var e,i;const a=t=>t.replace(/^\d+\.\s*/,"").replace(/[\s.]+$/,"").replace(/\s+/g," ").trim().toLowerCase(),o=a(String(null!==(e=t.title)&&void 0!==e?e:"")),s=String(null!==(i=t.description)&&void 0!==i?i:"").split("\n");for(;s.length&&(!s[0].trim()||a(s[0])===o);)s.shift();return s.join("\n")}_cleaning(){const t=this.entity("cleaning_assistant");return t&&!["idle","done","cancelled"].includes(t.state)?t:void 0}_renderCleaning(t){var e;const i=this._lang,a=t.attributes,o="vacuuming"===t.state,s="vacuum"===a.mode||"vacuum_to_waste"===a.mode;return Y`<div class="probe care-row cleaning">
      <span class="chip accent"><span class="dot"></span>${Vt(i,"cleaning_title")}</span>
      <span class="probe-text">
        <span class="task-description">${null!==(e=a.instructions)&&void 0!==e?e:""}</span>
        ${a.step&&a.steps?Y`<span class="muted">
              ${Vt(i,"cleaning_step",{step:a.step,steps:a.steps})}
            </span>`:J}
        <span class="task-actions">
          ${a.waiting||o?Y`<button class="task-button" @click=${()=>this._press("cleaning_next")}>
                ${Vt(i,o?"cleaning_more_time":"cleaning_next")}
              </button>`:J}
          <button class="task-button" @click=${()=>this._press("cleaning_stop")}>
            ${Vt(i,"cleaning_stop")}
          </button>
          ${s?Y`<button class="task-button" @click=${()=>this._press("cleaning_floor_clean")}>
                ${Vt(i,"cleaning_floor_clean")}
              </button>`:J}
        </span>
      </span>
    </div>`}_taskStarts(t,e){var i;if(e)return[];return(null!==(i=De[t.kind])&&void 0!==i?i:[]).filter(t=>this.eid(t))}_mudRain(t){this.hass&&this._pool&&Promise.resolve(this.hass.callService("poolwise","report_mud_rain",{config_entry_id:this._pool.entry_id,happened:t})).catch(()=>{})}_measureTask(t){return"measure_kit"===t.kind||"check_standard"===t.kind}_kitTask(t){var e;return Boolean(null===(e=this._pool)||void 0===e?void 0:e.kit_photo)&&this._measureTask(t)}_toggleKit(t){const e=this.renderRoot.querySelector("poolwise-kit-photo");this._kit&&(null==e?void 0:e.unsaved)?this._tell("kit_unsaved"):this._kit||this._tell(null),this._kit=this._kit===t?"":t}_tell(t,e){window.clearTimeout(this._noticeTimer),this._notice=t?{key:t,values:e}:null,t&&(this._noticeTimer=window.setTimeout(()=>this._notice=null,2e4))}_renderNotice(){var t;const e=this._notice;return e?Y`<div class="panel notice" role="alert">
      <span class="notice-text">${Vt(this._lang,e.key,null!==(t=e.values)&&void 0!==t?t:{})}</span>
      <button class="task-button notice-close" aria-label=${Vt(this._lang,"notice_dismiss")} @click=${()=>this._tell(null)}>
        ×
      </button>
    </div>`:J}_renderManualButton(){return Y`<button
      class="task-button manual-button"
      aria-expanded=${"manual"===this._kit?"true":"false"}
      @click=${()=>this._toggleKit("manual")}
    >
      ${Vt(this._lang,"task_log_manual")}
    </button>`}_answerFilter(t){this.hass&&this._pool&&Promise.resolve(this.hass.callService("poolwise","answer_filter_question",{config_entry_id:this._pool.entry_id,answer:t})).catch(()=>{})}_renderKitButton(){return Y`<button
      class="task-button kit-button"
      aria-expanded=${"photo"===this._kit?"true":"false"}
      @click=${()=>this._toggleKit("photo")}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M9 3 7.2 5H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3.2L15 3H9zm3 5a5 5 0 1 1 0 10 5 5 0 0 1 0-10zm0 2a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"
        />
      </svg>
      ${Vt(this._lang,"kit_button")}
    </button>`}_renderKitPhoto(){var t,e;if(!this._kit||!this._pool)return J;if("photo"===this._kit&&!this._pool.kit_photo)return J;const i=null!==(e=null===(t=this.entity("open_tasks"))||void 0===t?void 0:t.attributes.tasks)&&void 0!==e?e:[];return Y`<poolwise-kit-photo
      .hass=${this.hass}
      .entryId=${this._pool.entry_id}
      .language=${this._lang}
      .mode=${this._kit}
      .task=${Array.isArray(i)&&i.some(t=>this._measureTask(t))}
      @kit-closed=${t=>{var e;this._kit="",this._tell((null===(e=t.detail)||void 0===e?void 0:e.unsaved)?"kit_unsaved":null)}}
    ></poolwise-kit-photo>`}_press(t){const e=this.eid(t);this.hass&&e&&Promise.resolve(this.hass.callService("button","press",{entity_id:e})).catch(()=>{})}_taskDone(t,e){this.hass&&Promise.resolve(this.hass.callService("todo","update_item",{entity_id:t,item:e,status:"completed"})).catch(t=>{var e,i;"task_measure_not_logged"===(null==t?void 0:t.translation_key)&&this._tell("task_not_logged",{hours:null!==(i=null===(e=t.translation_placeholders)||void 0===e?void 0:e.hours)&&void 0!==i?i:"12"})})}_clock(t){const e=t instanceof Date?t:new Date(String(t));if(Number.isNaN(e.getTime()))return"—";const i=t=>String(t).padStart(2,"0");return`${i(e.getHours())}:${i(e.getMinutes())}`}_renderCare(){var t,e,i,a,o,s,n,r,l,d,h,c;const p=this._lang,u=[],_=(t,e,i,a=J)=>u.push(Y`<div class="probe care-row">
        <span class="chip ${t}"><span class="dot"></span>${e}</span>
        <span class="probe-text">${i}${a}</span>
      </div>`),m=this.entity("safe_to_swim");if(m&&("on"===m.state||"off"===m.state)){const t="on"===m.state;_(t?"ok":"bad",Vt(p,t?"swim_ok":"swim_no"),t?"":(g="swim",f=m.attributes.reasons,(Array.isArray(f)?f:[]).map(t=>Ot(p,g,t)).join(", ")))}var g,f;const b=this.entity("safety_stop");if("on"===(null==b?void 0:b.state)){const t=b.attributes.reason,e="no_flow"===t&&"no_power"===b.attributes.detail,i="no_flow"===t&&this.eid("acknowledge_safety_stop");u.push(Y`<div class="probe care-row safety-alert" role="alert">
        <span class="chip bad">${this._alarmIcon()}${Vt(p,"safety_stop")}</span>
        <span class="probe-text">
          ${e?Vt(p,"safety_no_power"):"no_flow"===t?Vt(p,"safety_no_flow"):Ot(p,"filter",t)}
          ${i?Y`<span class="task-actions">
                <button class="task-button" @click=${()=>this._press("acknowledge_safety_stop")}>
                  ${Vt(p,"safety_acknowledge")}
                </button>
              </span>`:J}
        </span>
      </div>`)}else!0===(null==b?void 0:b.attributes.watching)&&_("warn",Vt(p,"safety_acknowledged"),Vt(p,"safety_watching"));const v=this.entity("coordination");if(v&&"independent"!==v.state&&"unavailable"!==v.state){const t=v.attributes,e=[Ot(p,"coordination",v.state)],i=t.active_request;i&&e.push(Vt(p,"hold"===i.kind?"coord_hold":"coord_run",{time:this._clock(i.until),what:Ot(p,"request",i.reason)})),"cooperative"===v.state&&t.unmanaged_reason&&e.push(Vt(p,"coord_unmanaged",{reason:Ot(p,"refusal",t.unmanaged_reason)}));const a=t.last_result;a&&e.push(Vt(p,"coord_refused",{what:Ot(p,"request",a.what),reason:Ot(p,"refusal",a.reason||"rejected")}));_("degraded"===v.state||a?"warn":"cooperative"===v.state?"ok":"accent",Vt(p,"solarsplit"),e.join(" · "))}for(const o of Re){const s=null===(t=this.entity(`${o}_status`))||void 0===t?void 0:t.state;if("scale_unconfirmed"===s){_("bad",Vt(p,o),Vt(p,"scale_unconfirmed"));continue}const n=null===(i=null===(e=this.entity(`${o}_dose`))||void 0===e?void 0:e.attributes)||void 0===i?void 0:i.refusal;!n||"hold_rejected"!==s&&"stop_soon"!==s||_("warn",Vt(p,o),`${null!==(a=this.stateText(`${o}_status`))&&void 0!==a?a:s}: ${Ot(p,"refusal",n.reason||"rejected")}`)}for(const t of["ph","orp"]){const e=this.entity(`${t}_probe_decalibrated`);if("on"!==(null==e?void 0:e.state))continue;const i=!0===e.attributes.acknowledged;_(i?"warn":"bad",Vt(p,"ph"===t?"probe_ph":"probe_orp"),Vt(p,i?"probe_acknowledged":"probe_decalibrated"))}"on"===(null===(o=this.entity("frost_protection"))||void 0===o?void 0:o.state)&&_("accent",Vt(p,"frost"),Vt(p,"frost_on"));const w=this.entity("shock");w&&["pending","dosing","active"].includes(w.state)&&_("accent",Vt(p,"shock"),Ot(p,"shock",w.state));const y=this.entity("langelier_index"),x=this.value("langelier_index");if(y&&null!==x){const t=String(y.attributes.state||"unknown"),e=x>0?"+":x<0?"−":"";_("balanced"===t?"ok":t.startsWith("slightly")?"warn":"bad",Vt(p,"balance"),`${Vt(p,"lsi",{value:e+Gt(p,Math.abs(x),2)})} · ${Ot(p,"balance",t)}`,y.attributes.advice?Y`<span class="muted"> · ${y.attributes.advice}</span>`:J)}const k=this._renderAlkalinity();k!==J&&u.push(k);const $=this.entity("min_free_chlorine");!0===(null==$?void 0:$.attributes.high)&&_("warn","CYA",Vt(p,"cya_high",{cya:Gt(p,Number($.attributes.cyanuric_acid),0),min:Gt(p,this.value("min_free_chlorine"),1)}));const A=this.entity("filter_state");if(A&&"unavailable"!==A.state&&"unknown"!==A.state){const t="ok"===A.state?"ok":"learning"===A.state?"accent":"getting_dirty"===A.state?"warn":"bad",e=[Ot(p,"filter",A.state)],i=this.value("filter_hours");null!==i&&e.push(Vt(p,"filter_since",{hours:Gt(p,i,0)}));const a=this.value("pump_power_deviation");null!==a&&e.push(Vt(p,"filter_deviation",{percent:(a>0?"+":a<0?"−":"")+Gt(p,Math.abs(a),0)})),_(t,Vt(p,"filter"),e.join(" · "))}const M=this.entity("tablets"),S=this.value("tablets");M&&null!==S&&S>0&&_("accent",Vt(p,"tablets"),Vt(p,"tablets_left",{count:Gt(p,S,S%1?1:0),days:Gt(p,Number(M.attributes.days_left),1)}));const z=this.entity("manual_suggestion"),P=(null===(n=null===(s=null==z?void 0:z.attributes)||void 0===s?void 0:s.cheapest)||void 0===n?void 0:n.text)?String(z.attributes.cheapest.text):null,E=Array.isArray(null===(r=null==z?void 0:z.attributes)||void 0===r?void 0:r.steps)?z.attributes.steps.filter(t=>String(t)!==P):null===(l=null==z?void 0:z.attributes)||void 0===l?void 0:l.steps,C=Number(null===(d=null==z?void 0:z.attributes)||void 0===d?void 0:d.amount);let N=J;if(z&&Array.isArray(E)&&E.length&&Number.isFinite(C)&&C>0){const t=["liquid","granular","acid","acid_then_chlorine"].includes(z.state)?z.state:"liquid";N=Y`<div class="byhand">
        <div class="byhand-head">
          <span class="chip warn"><span class="dot"></span>${Vt(p,"by_hand")}</span>
          <b class="byhand-amount">${Gt(p,C,0)} ${"g"===z.attributes.unit?"g":"mL"}</b>
          <span class="byhand-what">${Vt(p,`byhand_${t}`)}</span>
        </div>
        <ol class="byhand-steps">
          ${E.map(t=>Y`<li>${String(t)}</li>`)}
        </ol>
        ${P?Y`<p class="byhand-cheapest">${P}</p>`:J}
      </div>`}else if("measure"===(null==z?void 0:z.state)&&Array.isArray(E)&&E.length)N=Y`<div class="byhand">
        <div class="byhand-head">
          <span class="chip warn"><span class="dot"></span>${Vt(p,"by_hand")}</span>
          <b class="byhand-amount">${Vt(p,"byhand_measure")}</b>
        </div>
        <ol class="byhand-steps">
          ${E.map(t=>Y`<li>${String(t)}</li>`)}
        </ol>
      </div>`;else{const t=null===(h=null==z?void 0:z.attributes)||void 0===h?void 0:h.suggestions;for(const e of Array.isArray(t)?t:[]){if(!(null==e?void 0:e.text))continue;if("alkalinity_up"===e.kind&&this.entity("total_alkalinity"))continue;const t=Number(e.cost_eur),i=null!==e.cost_eur&&void 0!==e.cost_eur&&Number.isFinite(t)?` (${Vt(p,e.cheapest?"byhand_cost_cheapest":"byhand_cost",{cost:this._money(t,null===(c=null==z?void 0:z.attributes)||void 0===c?void 0:c.currency)})})`:"";_("warn",Vt(p,"by_hand"),`${String(e.text)}${i}`)}}return u.length||N!==J?Y`<div class="panel probes care">${u}${N}</div>`:J}_renderAlkalinity(){var t,e;const i=this._lang,a=this.entity("total_alkalinity");if(!a)return J;const o=a.attributes,s=this.value("total_alkalinity");if(null===s&&!o.last_added_at)return J;const n=String(o.state||"ok"),r="ok"===n?"ok":"low"===n||"high"===n?"warn":"accent",l=[],d=Date.parse(String(o.measured_at)),h=Number.isFinite(d)?new Date(d).toLocaleDateString("es"===i?"es-ES":"en-GB",{day:"numeric",month:"short"}):null;if(null!==s){const t=`${Gt(i,s,0)} ppm`;!0===o.estimated?l.push(Vt(i,"alk_estimated",{value:t,measured:Gt(i,Number(o.measured),0),added:Gt(i,Number(o.added_ppm),0),date:null!=h?h:""})):l.push(Vt(i,"alk_measured",{value:t,date:null!=h?h:""}))}"ok"!==n&&l.push(Vt(i,`alk_${n}`)),o.held_by&&l.push(Vt(i,`alk_held_${o.held_by}`));const c=Number(o.suggested_grams),p=Number.isFinite(c)&&c>0;if(p){const a=this.entity("manual_suggestion"),o=null===(t=null==a?void 0:a.attributes)||void 0===t?void 0:t.suggestions,s=(Array.isArray(o)?o:[]).find(t=>"alkalinity_up"===(null==t?void 0:t.kind)),n=Number(null==s?void 0:s.cost_eur),r=null!==(null==s?void 0:s.cost_eur)&&void 0!==(null==s?void 0:s.cost_eur)&&Number.isFinite(n)?` (${Vt(i,"byhand_cost",{cost:this._money(n,null===(e=null==a?void 0:a.attributes)||void 0===e?void 0:e.currency)})})`:"";l.push(`${Vt(i,"alk_suggested",{grams:Gt(i,c,0)})}${r}`),!1===(null==s?void 0:s.pump_running)&&l.push(Vt(i,"alk_wait_pump"))}const u="alkalinity_increaser"===this._logging;return Y`<div class="probe care-row alkalinity">
      <span class="chip ${r}"><span class="dot"></span>${Vt(i,"alkalinity")}</span>
      <span class="probe-text">
        ${l.join(" · ")}
        ${u?Y`<form class="log" @submit=${t=>this._submitIncreaser(t)}>
              <label>
                <span class="muted">${Vt(i,"alk_log_amount")}</span>
                <input
                  type="number"
                  inputmode="decimal"
                  min="0"
                  step="any"
                  required
                  .value=${this._logValue}
                  @input=${t=>this._logValue=t.target.value}
                />
                <span class="muted">g</span>
              </label>
              <button type="submit" class="small-button primary">${Vt(i,"log_confirm")}</button>
              <button type="button" class="small-button" @click=${()=>this._logging=null}>
                ${Vt(i,"log_cancel")}
              </button>
              ${this._logError?Y`<span class="bad-text small">${Vt(i,"log_failed")}</span>`:J}
            </form>`:Y`<button
              class="small-button alk-log"
              @click=${()=>{this._logging="alkalinity_increaser",this._logError=!1,this._logValue=p?String(Math.round(c)):""}}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z" /></svg>
              ${Vt(i,"alk_log")}
            </button>`}
      </span>
    </div>`}_submitIncreaser(t){t.preventDefault();const e=Number(this._logValue.replace(",","."));this.hass&&this._pool&&Number.isFinite(e)&&!(e<=0)&&(this._logError=!1,this.hass.callService("poolwise","log_manual_dose",{config_entry_id:this._pool.entry_id,product:"alkalinity_increaser",amount:e}).then(()=>{"alkalinity_increaser"===this._logging&&(this._logging=null)}).catch(()=>{this._logError=!0}))}_money(t,e){const i="string"==typeof e&&e?e:"EUR";try{return new Intl.NumberFormat("es"===this._lang?"es-ES":"en-GB",{style:"currency",currency:i}).format(t)}catch{return`${Gt(this._lang,t,2)} ${i}`}}_renderCost(){const t=this._lang,e=(e,i)=>{var a;const o=this.entity(e),s=this.value(e);if(!o||null===s)return J;const n=o.attributes,r=null!==(a=n.currency)&&void 0!==a?a:n.unit_of_measurement,l=[],d=(e,i)=>{const a=Number(e);null!=e&&Number.isFinite(a)&&l.push(Vt(t,i,{cost:this._money(a,r)}))};d(n.electricity,"cost_electricity"),d(n.product,"cost_product");const h=Number(n.solar_share);return null!==n.solar_share&&void 0!==n.solar_share&&Number.isFinite(h)&&l.push(Vt(t,"cost_solar",{share:Gt(t,h,0)})),Y`<div class="cost-row">
        <span class="cost-label">${Vt(t,i)}</span>
        <b class="cost-total">${this._money(s,r)}</b>
        ${l.length?Y`<span class="cost-parts">${l.join(" · ")}</span>`:J}
      </div>`},i=e("cost_today","cost_today"),a=e("cost_month","cost_month");return i===J&&a===J?J:Y`<div class="panel cost">
      <span class="chip"><span class="dot"></span>${Vt(t,"cost")}</span>
      <div class="cost-rows">${i}${a}</div>
    </div>`}_renderExplanation(){const t=this.entity("explanation");if(!t)return J;const e=String(t.attributes.text||t.state);return Y`<div class="explanation">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3a9 9 0 0 0-7.800 13.500L3 21l4.700-1.200A9 9 0 1 0 12 3zm-1 5h2v2h-2zm0 4h2v5h-2z" />
      </svg>
      <p>${e}</p>
    </div>`}}si.properties={...Yt.properties,_history:{state:!0},_visible:{state:!0},_detail:{state:!0},_weatherOpen:{state:!0},_logging:{state:!0},_logValue:{state:!0},_logError:{state:!0},_pump:{state:!0},_pumpError:{state:!0},_prime:{state:!0},_primeError:{state:!0},_suction:{state:!0},_kit:{state:!0},_notice:{state:!0}},si.styles=[te,p`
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
      /* The lines under the temperature lie on the water, which is dark
         whatever the theme: on a light theme its dark text cannot be read
         there, so they get light text on a backing of their own. The
         backing takes the room of the margins, so the text stays where it
         was; what is under it moves down 4px when there is no room left. */
      :host([theme="auto"]:not([dark])) .on-water {
        width: fit-content;
        max-width: 100%;
        box-sizing: border-box;
        margin: 3px 0 4px;
        padding: 1px 8px;
        border-radius: 10px;
        color: #fff;
        background: rgba(4, 20, 36, 0.8);
      }
      :host([theme="auto"]:not([dark])) .on-water .sub {
        margin-top: 0;
        opacity: 1;
      }
      :host([theme="auto"]:not([dark])) .on-water .weather {
        margin-top: 2px;
        opacity: 1;
      }
      /* The warning colour of a light theme is made for a light background. */
      :host([theme="auto"]:not([dark])) .on-water .warn-text {
        color: #fbbf24;
      }
      :host([theme="auto"]:not([dark])) .on-water .note-text {
        opacity: 0.85;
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
      .suction-chip {
        display: inline-flex;
        align-items: center;
        min-width: 0;
        color: rgba(234, 247, 255, 0.86);
        white-space: nowrap;
      }
      .suction-chip svg {
        width: 15px;
        height: 15px;
        flex: none;
        fill: currentColor;
      }
      .suction-options {
        display: flex;
        flex-wrap: wrap;
        margin: 6px -3px 0;
      }
      .suction-options .dialog-button {
        margin: 3px;
        padding: 5px 11px;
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
      /* A light theme has no dark glass behind the water to help. */
      :host([theme="auto"]:not([dark])) .dose-detail {
        background: rgba(4, 20, 36, 0.8);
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

      /* The weather at a glance */
      .wx {
        padding: 8px 12px;
      }
      .wx-head {
        display: flex;
        align-items: center;
        gap: 10px;
        width: 100%;
        min-width: 0;
        margin: 0;
        padding: 0;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        text-align: left;
        cursor: pointer;
      }
      .wx-head:focus-visible {
        outline: 2px solid var(--pw-accent);
        outline-offset: 4px;
        border-radius: 8px;
      }
      .wx-head .chip {
        flex: none;
      }
      .wx-head .chip svg,
      .wx-more {
        width: 15px;
        height: 15px;
        flex: none;
        fill: none;
        stroke: currentColor;
        stroke-width: 1.800;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      /* A long line is cut short here and read whole in the detail. */
      .wx-line {
        flex: 1 1 auto;
        min-width: 0;
        font-size: 12.500px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .wx-more {
        color: var(--pw-muted);
        transition: transform 0.2s ease;
      }
      .wx.open .wx-more {
        transform: rotate(180deg);
      }
      .chip.alert-yellow {
        color: var(--pw-alert-yellow, #e6b800);
        border-color: var(--pw-alert-yellow, #e6b800);
      }
      .chip.alert-orange {
        color: var(--pw-alert-orange, #ff8c1a);
        border-color: var(--pw-alert-orange, #ff8c1a);
      }
      .chip.alert-red {
        color: var(--pw-alert-red, #ff4d4f);
        border-color: var(--pw-alert-red, #ff4d4f);
        background: var(--pw-bad-12);
      }
      .wx-note {
        margin: 6px 0 0;
        font-size: 11.500px;
        line-height: 1.35;
        color: var(--pw-muted);
        overflow-wrap: anywhere;
      }
      .wx-detail {
        margin-top: 8px;
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
        font-size: 12.500px;
        line-height: 1.4;
        overflow-wrap: anywhere;
      }
      .wx-detail p {
        margin: 0;
      }
      .wx-full {
        color: var(--primary-text-color);
      }
      .wx-title {
        margin: 8px 0 2px;
        font-size: 11px;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--pw-muted);
      }
      .wx-detail ul {
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .wx-detail li {
        position: relative;
        padding-left: 14px;
      }
      .wx-detail li + li {
        margin-top: 4px;
      }
      .wx-detail li b {
        font-weight: 600;
      }
      .wx-plan {
        display: block;
        color: var(--pw-muted);
      }
      .wx-dot {
        position: absolute;
        left: 0;
        top: 0.5em;
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--pw-accent);
      }
      .wx-dot.ok {
        background: var(--pw-ok);
      }
      .wx-dot.level-medium {
        background: var(--pw-warn);
      }
      .wx-dot.level-high {
        background: var(--pw-bad);
      }
      .wx-dot.alert-yellow {
        background: var(--pw-alert-yellow, #e6b800);
      }
      .wx-dot.alert-orange {
        background: var(--pw-alert-orange, #ff8c1a);
      }
      .wx-dot.alert-red {
        background: var(--pw-alert-red, #ff4d4f);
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
      .correction {
        font-size: 11px;
        line-height: 1.300;
        color: var(--pw-muted);
        text-align: center;
        font-variant-numeric: tabular-nums;
      }
      .correction .estimate {
        font-weight: 600;
        color: var(--pw-text);
        margin-right: 4px;
        padding: 0 6px;
        border-radius: 999px;
        border: 1px solid var(--pw-panel-border);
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
      .alkalinity .alk-log,
      .alkalinity .log {
        margin-top: 4px;
      }
      .alkalinity .probe-text {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        min-width: 0;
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
        min-width: 0;
        overflow-wrap: anywhere;
      }
      .byhand-steps {
        overflow-wrap: anywhere;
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
      .byhand-cheapest {
        margin: 6px 0 0;
        padding: 6px 10px;
        border-radius: 10px;
        font-size: 12.500px;
        line-height: 1.4;
        color: var(--primary-text-color);
        background: var(--pw-accent-12, rgba(127, 127, 127, 0.12));
        overflow-wrap: anywhere;
      }

      /* Cost */
      .cost {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-start;
        gap: 6px 12px;
      }
      .cost > .chip {
        flex: none;
        max-width: 100%;
        box-sizing: border-box;
      }
      .cost-rows {
        flex: 1 1 200px;
        min-width: 0;
        display: grid;
        gap: 4px;
      }
      .cost-row {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        min-width: 0;
        font-size: 12.500px;
        line-height: 1.4;
      }
      .cost-label {
        color: var(--pw-muted);
      }
      .cost-total {
        font-size: 14px;
        color: var(--primary-text-color);
        font-variant-numeric: tabular-nums;
      }
      .cost-parts {
        flex: 1 1 auto;
        min-width: 0;
        color: var(--pw-muted);
        overflow-wrap: anywhere;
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
      .prime-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 4px;
      }
      .priming-text {
        color: var(--pw-product-line);
        font-weight: 600;
      }
      .task-button.prime-button {
        font-size: 11px;
        padding: 2px 10px;
      }
      .prime-dialog {
        font-size: 12.500px;
        line-height: 1.350;
        border-color: var(--pw-acid);
      }
      .prime-dialog.chlorine {
        border-color: var(--pw-chlorine);
      }
      .prime-dialog b {
        display: block;
        font-size: 14px;
        font-weight: 650;
      }
      .prime-dialog p {
        margin: 4px 0 0;
      }
      .prime-dialog .task-actions {
        margin-top: 8px;
      }
      .prime-failed {
        display: flex;
        align-items: center;
        gap: 5px;
      }
      .prime-failed .alarm-icon,
      .safety-alert .chip .alarm-icon {
        width: 12px;
        height: 12px;
        flex: none;
        animation: none;
      }
      .safety-alert {
        padding: 6px 8px;
        border-radius: 10px;
        border: 1px solid var(--pw-bad);
      }
      .safety-alert .chip .alarm-icon {
        margin-right: 5px;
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
        overflow-wrap: anywhere;
      }
      /* A name too long for its chip is cut short, never past the card. */
      .probe > .chip,
      .byhand-head > .chip {
        max-width: 100%;
        box-sizing: border-box;
        white-space: normal;
        overflow-wrap: anywhere;
      }

      /* Tasks for the user */
      .tasks-title {
        font-size: 12px;
        font-weight: 600;
        color: var(--pw-muted);
      }
      /* A task: a mark, then its title and what to do, on as many lines
         as they need. */
      .probe.task {
        flex-wrap: nowrap;
        align-items: flex-start;
      }
      .task-mark {
        display: flex;
        align-items: center;
        flex: none;
        height: 18px;
        color: var(--pw-warn);
      }
      .task-body {
        flex: 1 1 0;
      }
      .task-title {
        display: block;
        font-size: 13px;
        font-weight: 600;
        line-height: 18px;
        color: var(--pw-text);
      }
      .task-description {
        display: block;
        white-space: pre-line;
      }
      .task-title + .task-description {
        margin-top: 2px;
        color: var(--pw-muted);
      }
      .task-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 6px;
      }
      .kit-button {
        display: inline-flex;
        align-items: center;
      }
      /* Something just done, or not done: nothing was saved, nothing logged. */
      .panel.notice {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        border-color: var(--pw-warn);
        font-size: 13px;
        font-weight: 600;
      }
      .notice-text {
        flex: 1 1 0;
        min-width: 0;
        overflow-wrap: anywhere;
      }
      .notice-close {
        flex: none;
        padding: 0 9px;
        line-height: 22px;
      }
      .kit-button svg {
        width: 14px;
        height: 14px;
        margin-right: 5px;
        fill: currentColor;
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
      ${Qt("(min-width: 620px)","pw-wide",[[".pool","grid-column:1;height:auto;min-height:230px"],[".gauges","grid-column:2"],[".bottles","grid-column:1"],[".probes","grid-column:2"],[".big","font-size:54px"]])}
      ${Qt("(max-width: 380px)","pw-narrow",[["ha-card","padding:12px"],[".bottles","grid-template-columns:1fr"],[".big","font-size:38px"],[".pool","height:170px"],[".reading","font-size:23px"],[".boost span small","display:none"]])}
      /* Without the blur behind them, the chips over the water need more body. */
      ${function(t){const e=t.map(([t,e])=>`${t}{${e}}`).join(""),i=t.map(([t,e])=>`${(t=>t.split(",").map(t=>`:host([effects="light"]) ${t.trim()},:host([effects="off"]) ${t.trim()}`).join(","))(t)}{${e};-webkit-backdrop-filter:none;backdrop-filter:none}`).join("");return c(`@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))){${e}}${i}`)}([[".pool-actions .chip","background:rgba(4,20,36,0.78)"],[".pool-actions .chip.bad","background:rgba(110,14,32,0.82)"],[".boost","background:linear-gradient(135deg,rgba(40,150,190,0.85),rgba(40,96,200,0.85))"],[".boost.active","background:linear-gradient(135deg,rgba(214,150,20,0.9),rgba(214,96,20,0.9))"]])}
      ${Zt([[".water-temp > * + *","left",4],[".pool-actions > * + *:not(.boost)","left",8],[".boost > * + *","left",8],[".gauge > * + *","top",4],[".trend svg","right",3],[".gauge-status > * + *","left",6],[".legend > span","right",14],[".legend span > i","right",5],[".bottle > * + *","left",12],[".bottle-level > .chip","left",6],[".probes > * + *","top",8],[".probe > * + *","left",10],[".explanation > * + *","left",10],[".gauge-name > * + *","left",5],[".manual > * + *","top",6],[".log > * + *","left",6],[".log label > * + *","left",6],[".small-button > svg","right",4],[".dose-detail > * + *","left",10],[".pump-dialog > * + *","top",8],[".dialog-actions > * + *","left",8],[".dialog-body .failed > * + *","left",5],[".unconfirmed > * + *","left",4]])}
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
    `];const ni=[["poolwise-card",si],["poolwise-chart-card",de],["poolwise-card-editor",class extends fe{constructor(){super(...arguments),this.sections=he,this.withRange=!1,this.withDosing=!0}}],["poolwise-chart-card-editor",class extends fe{constructor(){super(...arguments),this.sections=_e,this.withRange=!0}}],["poolwise-kit-photo",Ce]];for(const[t,e]of ni)customElements.get(t)||customElements.define(t,e);const ri=window;ri.customCards=ri.customCards||[];const li=(document.documentElement.lang||navigator.language||"").toLowerCase().startsWith("es"),di=[{type:"poolwise-card",name:"PoolWise",description:li?"La piscina de un vistazo: agua, pH, ORP, plan de filtrado, garrafas y sondas.":"The pool at a glance: water, pH, ORP, filtration plan, bottles and probes.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"},{type:"poolwise-chart-card",name:li?"Gráficas de PoolWise":"PoolWise charts",description:li?"pH, ORP, temperatura, producto dosificado y horas de filtrado a lo largo del tiempo.":"pH, ORP, temperature, product dosed and filtration hours over time.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"}];for(const t of di)ri.customCards.some(e=>e.type===t.type)||ri.customCards.push(t);
