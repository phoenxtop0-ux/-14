const byId = id => document.getElementById(id);
const dialog = byId('dialog');
const panel = byId('body');
let user = null;
let categories = [];
let dialogVersion = 0;

function element(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function button(label, fn, cls) {
  const b = element('button', label, cls);
  b.type = 'button'; b.addEventListener('click', fn); return b;
}
async function api(url, method='GET', payload) {
  const options = {method};
  if (payload !== undefined) {
    options.headers = {'Content-Type':'application/json'};
    options.body = JSON.stringify(payload);
  }
  const response = await fetch('/api/' + url, options);
  const data = response.status === 204 ? null : await response.json();
  if (!response.ok) throw Error(typeof data?.detail === 'string' ? data.detail : 'Проверьте значения полей');
  return data;
}
function modal(title) {
  dialogVersion++;
  byId('modal-title').textContent = title;
  panel.replaceChildren();
  byId('feedback').textContent = '';
  if (!dialog.open) dialog.showModal();
  return dialogVersion;
}
byId('close').onclick = () => dialog.close();
dialog.addEventListener('close', () => dialogVersion++);
function showError(e) { (dialog.open ? byId('feedback') : byId('status')).textContent = e.message; }
function field(form, label, name, type, value='') {
  const l = element('label',label);
  const input = element(type==='textarea' || type==='select' ? type : 'input');
  if (input.tagName === 'INPUT') input.type = type;
  input.name = name; input.required = true; input.value = value;
  l.append(input); form.append(l); return input;
}
function submit(form,label,handler) {
  const b = element('button', label); b.type='submit'; form.append(b);
  form.onsubmit = async event => {
    event.preventDefault(); b.disabled=true; byId('feedback').textContent='';
    try { await handler(); } catch(e) {showError(e);} finally {b.disabled=false;}
  };
}
const rub = n => new Intl.NumberFormat('ru-RU').format(n) + ' ₽';
function art(item, cls) {
  const image = element('img',undefined,cls);
  image.src='art/'+item.artwork+'.jpg'; image.alt='Постер «'+item.title+'»'; return image;
}
async function catalog() {
  const records = await api('posters');
  byId('cards').replaceChildren(); byId('count').textContent='Работ в коллекции: '+records.length;
  for (const item of records) {
    const card=element('article',undefined,'work'), image=element('div',undefined,'shot'), info=element('div',undefined,'info');
    image.append(art(item)); info.append(element('h2',item.title),element('p',item.category+' / A3 / '+rub(item.price_rub),'meta'),
      button('Подробнее',()=>detail(item).catch(showError),'open'));
    card.append(image,info);byId('cards').append(card);
  }
}
function controls() {
  byId('account').textContent=user ? user.username+' · Выйти' : 'Войти';
  byId('new').hidden=user?.role!=='editor';
}
function login(after) {
  modal('Вход в мастерскую');
  const f=element('form'), name=field(f,'Логин','username','text'), pwd=field(f,'Пароль','password','password');
  name.autocomplete='username';pwd.autocomplete='current-password';
  panel.append(f,element('p','Учебный вход для просмотра и редактирования каталога указан в README.','note'));
  submit(f,'Войти',async()=>{user=await api('login','POST',{username:name.value,password:pwd.value});controls();if(after) await after();else dialog.close();});
}
byId('account').onclick=async()=>{try{if(user){await api('logout','POST');user=null;controls();}else login();}catch(e){showError(e);}};
function edit(item) {
  modal(item ? 'Изменить постер' : 'Новый постер');
  const f=element('form'), title=field(f,'Название','title','text',item?.title), price=field(f,'Цена, руб.','price','number',item?.price_rub||1500);
  title.maxLength=70;price.min=1;price.max=1000000;price.step=1;
  const cat=field(f,'Категория','category','select');
  for(const c of categories)cat.add(new Option(c.name,c.id));cat.value=item?.category_id||categories[0].id;
  const img=field(f,'Графика','artwork','select');
  for(const [k,v] of [['tide','Волны'],['arc','Арка'],['field','Поле']])img.add(new Option(v,k));
  img.value=item?.artwork||'field';panel.append(f);
  submit(f,'Сохранить',async()=>{await api(item?'posters/'+item.id:'posters',item?'PUT':'POST',
    {title:title.value.trim(),price_rub:Number(price.value),artwork:img.value,category_id:Number(cat.value)});
    await catalog();dialog.close();});
}
byId('new').onclick=()=>edit(null);
function reviewRow(r) {
  const row=element('div',undefined,'review');
  row.append(element('strong',r.username),element('p',r.body));return row;
}
async function detail(item) {
  const version=modal(item.title);
  const result=await api('posters/'+item.id+'/reviews');
  if(version!==dialogVersion||!dialog.open)return;
  panel.append(art(item,'detail-art'),element('p',item.category+' / Формат A3'),element('p',rub(item.price_rub)));
  if(user?.role==='editor'){
    const actions=element('div',undefined,'actions');
    actions.append(button('Изменить',()=>edit(item)),button('Удалить',()=>{
      modal('Удалить «'+item.title+'»?');panel.append(element('p','Вместе с работой будут удалены ее отзывы.'));
      const a=element('div',undefined,'actions');a.append(button('Отмена',()=>windowDetail()),button('Удалить постер',async()=>{
        try{await api('posters/'+item.id,'DELETE');await catalog();dialog.close();}catch(e){showError(e);}
      },'danger'));panel.append(a);
    },'quiet'));panel.append(actions);
  }
  const windowDetail=()=>detail(item).catch(showError);
  const section=element('section',undefined,'reviews'), list=element('div');
  section.append(element('h3','Отзывы'),list);panel.append(section);
  for(const r of result.reviews)list.append(reviewRow(r));
  if(!result.reviews.length)list.append(element('p','Пока нет отзывов.','empty'));
  if(!user){section.append(button('Войти для отзыва',()=>login(windowDetail),'quiet'));return;}
  const form=element('form'), body=field(form,'Ваш отзыв','body','textarea');body.maxLength=500;section.append(form);
  submit(form,'Отправить отзыв',async()=>{const r=await api('posters/'+item.id+'/reviews','POST',{body:body.value.trim()});
    list.querySelector('.empty')?.remove();list.append(reviewRow(r));form.reset();});
}
async function init() {
  try {
    categories=await api('categories');
    const me=await fetch('/api/me');if(me.ok)user=await me.json();
    controls();await catalog();
  } catch(e) {byId('count').textContent='Каталог недоступен';showError(e);}
}
init();
