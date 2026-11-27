/**
 * SuperCover: type a title, pick a background, save a notebook cover.
 * Screens: the maker (preview, words, options, backgrounds; Save at the top),
 * "Backgrounds to show" (which backgrounds the maker lists), and a folder picker.
 */
import React, {useCallback, useEffect, useRef, useState} from 'react';
import {Image, NativeModules, Pressable, ScrollView, StyleSheet, Text, TextInput, View, useWindowDimensions} from 'react-native';
import {PluginManager} from 'sn-plugin-lib';
import {STYLES, Style} from './src/styles';
import {JOST_BOLD, JOST_SEMIBOLD} from './src/fonts';

const N = NativeModules.SuperCoverNative;
const ROOT = '/storage/emulated/0';
const TOP_FOLDERS = ['MyStyle', 'Note', 'Document', 'EXPORT', 'INBOX', 'SCREENSHOT'];
const DEFAULT_FOLDER = `${ROOT}/MyStyle/Covers`;
const OWN_FOLDER = `${ROOT}/MyStyle/SuperCover/Backgrounds`;
const CONFIG = `${ROOT}/MyStyle/Plugins/SuperCover/config.json`;
const INK = '#000000';

type Config = {hidden: string[]; folder: string};
type Choice = Style & {path?: string};

async function grant(): Promise<boolean> {
  // read and write are needed; delete is optional (it lets a replaced file show at once)
  for (const p of ['plugin.permission.FILE:READ', 'plugin.permission.FILE:WRITE', 'plugin.permission.FILE:DELETE']) {
    try {
      if ((await PluginManager.hasPermission(p)) === 1) continue;
      const r = await PluginManager.requestPermission(p, 'SuperCover saves your covers, reads your own backgrounds, and replaces old covers when you save over them.');
      if (r !== 1 && r !== 2 && !p.endsWith('DELETE')) return false;
    } catch {
      /* older firmware has no permission API */
    }
  }
  return true;
}

/** Where a bundled picture is on the tablet. The asset uri is a file path in a
 *  plugin build; if it is only a resource name, look in the plugin's own folder. */
async function bundledPath(asset: any): Promise<string> {
  const uri: string = Image.resolveAssetSource(asset)?.uri ?? '';
  if (uri.startsWith('file://') || uri.startsWith('/')) return uri.replace(/^file:\/\//, '');
  let dir = '';
  try {
    dir = (await PluginManager.getPluginDirPath()) ?? '';
  } catch {}
  dir = dir.replace(/\/$/, '');
  for (const sub of ['drawable-mdpi', 'res/drawable-mdpi', '']) {
    const p = `${dir}/${sub ? sub + '/' : ''}${uri}.png`;
    if (await N.exists(p)) return p;
  }
  throw new Error(`background picture not found (${uri})`);
}

function fileName(t1: string, t2: string): string {
  const n = [t1, t2].map(s => s.trim()).filter(Boolean).join(' ');
  const clean = n.replace(/[\\/:*?"<>|]/g, '').replace(/\s+/g, ' ').trim();
  return clean || 'Cover';
}

function shown(path: string): string {
  return path.startsWith(ROOT) ? path.slice(ROOT.length + 1) || 'Tablet' : path;
}

// ------------------------------------------------------------------ small parts
function Btn({label, onPress, primary, on, small}: {label: string; onPress: () => void; primary?: boolean; on?: boolean; small?: boolean}) {
  const filled = primary || on;
  return (
    <Pressable onPress={onPress} style={[st.btn, small && st.btnSmall, filled && {backgroundColor: INK}]}>
      <Text style={[st.btnText, small && {fontSize: 19}, filled && {color: '#ffffff'}]}>{label}</Text>
    </Pressable>
  );
}

function Field({label, value, onChange, placeholder}: {label: string; value: string; onChange: (s: string) => void; placeholder?: string}) {
  return (
    <View style={{marginBottom: 10}}>
      <Text style={st.label}>{label}</Text>
      <TextInput value={value} onChangeText={onChange} placeholder={placeholder} placeholderTextColor="#888888" showSoftInputOnFocus style={st.input} />
    </View>
  );
}

function Swatch({s, size, selected, ticked, onPress}: {s: Choice; size: number; selected?: boolean; ticked?: boolean; onPress: () => void}) {
  const h = Math.round(size * 4 / 3);
  return (
    <Pressable onPress={onPress} style={{width: size + 8, marginRight: 10, marginBottom: 12, opacity: ticked === false ? 0.35 : 1}}>
      <View style={{borderWidth: selected ? 5 : 1, borderColor: INK, padding: selected ? 0 : 4}}>
        {s.group === 'plain' ? (
          <View style={{width: size - 2, height: h, backgroundColor: `rgb(${s.shade},${s.shade},${s.shade})`}} />
        ) : (
          <Image source={s.path ? {uri: `file://${s.path}`} : s.thumb} style={{width: size - 2, height: h}} resizeMode="cover" />
        )}
        {ticked !== undefined && (
          <View style={[st.tick, {backgroundColor: ticked ? INK : '#ffffff'}]}>
            <Text style={{color: ticked ? '#ffffff' : INK, fontSize: 22, fontWeight: '700'}}>{ticked ? '✓' : ''}</Text>
          </View>
        )}
      </View>
      <Text style={st.swName} numberOfLines={2}>{s.name}</Text>
    </Pressable>
  );
}

// ------------------------------------------------------------------ folder picker
function FolderPicker({start, onPick, onCancel}: {start: string; onPick: (p: string) => void; onCancel: () => void}) {
  const [path, setPath] = useState(start);
  const [folders, setFolders] = useState<string[]>([]);
  const [newName, setNewName] = useState('');
  const [msg, setMsg] = useState('');
  const atTop = path === ROOT;

  const load = useCallback(async (p: string) => {
    setPath(p);
    setMsg('');
    if (p === ROOT) setFolders(TOP_FOLDERS);
    else setFolders(await N.listFolders(p));
  }, []);
  useEffect(() => {
    load(start).catch(() => load(ROOT));
  }, [load, start]);

  const up = () => {
    const i = path.lastIndexOf('/');
    const parent = path.slice(0, i);
    load(parent.length <= ROOT.length ? ROOT : parent);
  };
  const create = async () => {
    const n = newName.trim().replace(/[\\/:*?"<>|]/g, '');
    if (!n) return;
    if (await N.makeFolder(`${path}/${n}`)) {
      setNewName('');
      await load(`${path}/${n}`);
    } else setMsg('Could not make that folder.');
  };

  return (
    <View style={st.wrap}>
      <View style={st.bar}>
        <Text style={st.title}>Save covers in…</Text>
        <Btn label="Cancel" onPress={onCancel} />
      </View>
      <Text style={st.path}>{shown(path)}</Text>
      <View style={st.row}>
        {!atTop && <Btn label="‹ Up" onPress={up} />}
        {!atTop && <Btn primary label="Save here" onPress={() => onPick(path)} />}
      </View>
      {atTop && <Text style={st.p}>Open a folder, then tap Save here. The tablet only lets plugins use these folders.</Text>}
      <ScrollView style={{flex: 1, borderTopWidth: 2, borderColor: INK, marginTop: 10}}>
        {folders.length === 0 && <Text style={[st.p, {marginTop: 14}]}>No folders inside this one.</Text>}
        {folders.map(f => (
          <Pressable key={f} onPress={() => load(`${path}/${f}`)} style={st.folderRow}>
            <Text style={st.folderText}>▸  {f}</Text>
          </Pressable>
        ))}
      </ScrollView>
      {!atTop && (
        <View style={[st.row, {marginTop: 10}]}>
          <TextInput value={newName} onChangeText={setNewName} placeholder="New folder name" placeholderTextColor="#888888" showSoftInputOnFocus style={[st.input, {flex: 1, marginRight: 10}]} />
          <Btn label="Make folder" onPress={create} />
        </View>
      )}
      {msg ? <Text style={st.p}>{msg}</Text> : null}
    </View>
  );
}

// ------------------------------------------------------------------ backgrounds to show
function Settings({all, hidden, onChange, onDone}: {all: Choice[]; hidden: string[]; onChange: (h: string[]) => void; onDone: () => void}) {
  const {width} = useWindowDimensions();
  const cols = width > 800 ? 5 : 4;
  const size = Math.floor((width - 56) / cols) - 18;
  const toggle = (id: string) => onChange(hidden.includes(id) ? hidden.filter(h => h !== id) : [...hidden, id]);
  const groups: [string, Choice[]][] = [
    ['Plain', all.filter(s => s.group === 'plain' && !s.path)],
    ['Patterns', all.filter(s => s.group === 'pattern' && !s.path)],
    ['Your own', all.filter(s => s.path)],
  ];
  const shownCount = all.filter(s => !hidden.includes(s.id)).length;
  return (
    <View style={st.wrap}>
      <View style={st.bar}>
        <Text style={st.title}>Backgrounds to show</Text>
        <Text style={[st.p, {marginBottom: 0}]}>Showing {shownCount} of {all.length}</Text>
        <Btn primary label="Done" onPress={onDone} />
      </View>
      <Text style={st.p}>Ticked backgrounds appear on the cover screen. Untick any you never use.</Text>
      <ScrollView style={{flex: 1, borderTopWidth: 2, borderColor: INK}}>
        {groups.map(([name, list]) => {
          const on = list.filter(s => !hidden.includes(s.id)).length;
          const ids = list.map(s => s.id);
          return (
            <View key={name}>
              <View style={[st.row, {marginTop: 12}]}>
                <Text style={[st.h2, {flex: 1, marginBottom: 0, marginTop: 0}]}>
                  {name}
                  {list.length ? ` · ${on} of ${list.length} shown` : ''}
                </Text>
                {list.length > 0 && <Btn small label="Show all" onPress={() => onChange(hidden.filter(h => !ids.includes(h)))} />}
                {list.length > 0 && <Btn small label="Hide all" onPress={() => onChange([...hidden.filter(h => !ids.includes(h)), ...ids])} />}
              </View>
              {list.length === 0 ? (
                <Text style={st.p}>None yet. Put pictures in MyStyle/SuperCover/Backgrounds and open SuperCover again.</Text>
              ) : (
                <View style={st.grid}>
                  {list.map(s => (
                    <Swatch key={s.id} s={s} size={size} ticked={!hidden.includes(s.id)} onPress={() => toggle(s.id)} />
                  ))}
                </View>
              )}
            </View>
          );
        })}
        <View style={{height: 40}} />
      </ScrollView>
    </View>
  );
}

// ------------------------------------------------------------------ maker
export default function App(): React.JSX.Element {
  const {width} = useWindowDimensions();
  const [screen, setScreen] = useState<'make' | 'styles' | 'folder'>('make');
  const [ready, setReady] = useState(false);
  const [page, setPage] = useState({width: 1920, height: 2560});
  const [cfg, setCfg] = useState<Config>({hidden: [], folder: DEFAULT_FOLDER});
  const [own, setOwn] = useState<Choice[]>([]);
  const [t1, setT1] = useState('');
  const [t2, setT2] = useState('Notes');
  const [l1, setL1] = useState('Those who can, write!');
  const [l2, setL2] = useState('Supernote');
  const [caps, setCaps] = useState(true);
  const [style, setStyle] = useState<Choice>(STYLES[0]);
  const [text, setText] = useState<'white' | 'black'>('white');
  const [label, setLabel] = useState<'none' | 'band' | 'box'>('none');
  const [ground, setGround] = useState<'black' | 'white'>('black');
  const [frame, setFrame] = useState(true);
  const [name, setName] = useState('');
  const [nameEdited, setNameEdited] = useState(false);
  const [preview, setPreview] = useState('');
  const [msg, setMsg] = useState('');
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const cache = useRef('');
  const seq = useRef(0);

  const all: Choice[] = [...STYLES, ...own];
  const visible = all.filter(s => !cfg.hidden.includes(s.id));

  // start up: fonts, page size, permissions, settings, own backgrounds
  useEffect(() => {
    (async () => {
      try {
        await N.init(JOST_BOLD, JOST_SEMIBOLD);
        setPage(await N.pageSize());
        cache.current = await N.cacheDir();
        if (!(await grant())) setMsg('SuperCover needs file access to save covers. Allow it when asked.');
        try {
          const raw = await N.readText(CONFIG);
          if (raw) {
            const c = JSON.parse(raw);
            setCfg({hidden: Array.isArray(c.hidden) ? c.hidden : [], folder: c.folder || DEFAULT_FOLDER});
          }
        } catch {}
        try {
          const imgs: string[] = await N.listImages(OWN_FOLDER);
          setOwn(imgs.map(p => ({id: `own:${p.split('/').pop()}`, name: (p.split('/').pop() || '').replace(/\.[^.]+$/, ''), group: 'pattern', path: p, text: 'white', label: 'band'})));
        } catch {}
        setReady(true);
      } catch (e: any) {
        setMsg(`Could not start: ${e?.message ?? e}`);
      }
    })();
  }, []);

  const saveCfg = (c: Config) => {
    setCfg(c);
    N.writeText(CONFIG, JSON.stringify(c, null, 2)).catch(() => {});
  };

  // picking a background changes only the background; every other choice stays
  const pick = (s: Choice) => setStyle(s);

  const big = (s: string) => (caps ? s.toUpperCase() : s);
  const spec = async (w: number, h: number) => ({
    title1: big(t1.trim()),
    title2: big(t2.trim()),
    line1: l1.trim(),
    line2: l2.trim(),
    width: w,
    height: h,
    shade: style.shade ?? 0,
    bgPath: style.path ? style.path : style.bg ? await bundledPath(style.bg) : '',
    text,
    label,
    ground,
    frame,
  });

  // redraw the preview a moment after the last change (kinder to e-ink than every keystroke)
  useEffect(() => {
    if (!ready) return;
    const timer = setTimeout(async () => {
      const n = ++seq.current;
      // own, never-reused names: plugins share one cache folder and the screen keeps pictures by name
      const out = `${cache.current}/supercover-${Date.now()}-${n}.png`;
      try {
        await N.render(await spec(Math.round(page.width / 4), Math.round(page.height / 4)), out);
        if (n !== seq.current) return;
        setPreview(old => {
          if (old) N.deleteFile(old).catch(() => {});
          return out;
        });
      } catch (e: any) {
        setMsg(`Preview failed: ${e?.message ?? e}`);
      }
    }, 700);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, t1, t2, l1, l2, caps, style, text, label, ground, frame, page]);

  useEffect(() => {
    if (!nameEdited) setName(fileName(t1, t2));
  }, [t1, t2, nameEdited]);

  const target = `${cfg.folder}/${(name.trim() || fileName(t1, t2)).replace(/[\\/:*?"<>|]/g, '')}.png`;

  const save = async (replace = false) => {
    if (busy) return;
    setMsg('');
    if (!replace && (await N.exists(target))) {
      setConfirm(target);
      return;
    }
    setConfirm('');
    setBusy(true);
    try {
      if (!(await grant())) throw new Error('file access was not allowed');
      const r = await N.render(await spec(page.width, page.height), target);
      setMsg(
        r?.fresh === false
          ? `Saved: ${shown(target)}. The tablet may keep showing the old cover: allow SuperCover to delete files (Settings → Apps → Plugins) so replacing works fully.`
          : `Saved: ${shown(target)}`,
      );
    } catch (e: any) {
      setMsg(`Could not save: ${e?.message ?? e}`);
    }
    setBusy(false);
  };

  if (screen === 'styles') return <Settings all={all} hidden={cfg.hidden} onChange={h => saveCfg({...cfg, hidden: h})} onDone={() => setScreen('make')} />;
  if (screen === 'folder')
    return (
      <FolderPicker
        start={cfg.folder}
        onCancel={() => setScreen('make')}
        onPick={p => {
          saveCfg({...cfg, folder: p});
          setScreen('make');
        }}
      />
    );

  const wide = width > 800;
  const pw = Math.min(Math.round(width * (wide ? 0.3 : 0.34)), 340);
  const sw = Math.floor((width - 56) / (wide ? 5 : 4)) - 18;

  const top = (
    <View style={{flexDirection: 'row', marginTop: 12}}>
      <View style={{width: pw, height: Math.round(pw * page.height / page.width), borderWidth: 1, borderColor: INK, marginRight: 20}}>
        {preview ? <Image source={{uri: `file://${preview}`}} style={{flex: 1}} resizeMode="contain" fadeDuration={0} /> : <Text style={[st.p, {margin: 12}]}>{ready ? 'Drawing…' : 'Starting…'}</Text>}
      </View>
      <View style={{flex: 1}}>
        <View style={{flexDirection: 'row'}}>
          <View style={{flex: 1, marginRight: 10}}>
            <Field label="Title" value={t1} onChange={setT1} placeholder="e.g. Work" />
          </View>
          <View style={{flex: 1}}>
            <Field label="Second line" value={t2} onChange={setT2} placeholder="e.g. Notes" />
          </View>
        </View>
        <Field label="Small line 1" value={l1} onChange={setL1} />
        <Field label="Small line 2" value={l2} onChange={setL2} />
      </View>
    </View>
  );
  const options = (
    <View style={{marginTop: 4}}>
      <View style={st.row}>
        <Text style={[st.label, st.optLabel]}>Title</Text>
        <Btn small on={caps} label="CAPITALS" onPress={() => setCaps(true)} />
        <Btn small on={!caps} label="As typed" onPress={() => setCaps(false)} />
      </View>
      <View style={st.row}>
        <Text style={[st.label, st.optLabel]}>Letters</Text>
        <Btn small on={text === 'white'} label="White" onPress={() => setText('white')} />
        <Btn small on={text === 'black'} label="Black" onPress={() => setText('black')} />
      </View>
      <View style={st.row}>
        <Text style={[st.label, st.optLabel]}>Behind title</Text>
        <Btn small on={label === 'none'} label="Nothing" onPress={() => setLabel('none')} />
        <Btn small on={label === 'band'} label="Full-width band" onPress={() => setLabel('band')} />
        <Btn small on={label === 'box'} label="Box" onPress={() => setLabel('box')} />
      </View>
      {label !== 'none' && (
        <View style={st.row}>
          <Text style={[st.label, st.optLabel]}>{label === 'band' ? 'Band' : 'Box'}</Text>
          <Btn small on={ground === 'black'} label="Black" onPress={() => setGround('black')} />
          <Btn small on={ground === 'white'} label="White" onPress={() => setGround('white')} />
          <Text style={[st.label, {marginLeft: 14, marginBottom: 0}]}>Frame </Text>
          <Btn small on={frame} label="Framed" onPress={() => setFrame(true)} />
          <Btn small on={!frame} label="Unframed" onPress={() => setFrame(false)} />
        </View>
      )}
    </View>
  );
  const grid = (
    <>
      <View style={[st.row, {borderTopWidth: 2, borderColor: INK, paddingTop: 10, marginBottom: 10}]}>
        <Text style={[st.h2, {flex: 1, marginBottom: 0, marginTop: 0}]}>Background: {style.name}</Text>
        <Btn small label="Edit list" onPress={() => setScreen('styles')} />
      </View>
      <View style={st.grid}>
        {visible.map(s => (
          <Swatch key={s.id} s={s} size={sw} selected={s.id === style.id} onPress={() => pick(s)} />
        ))}
        {visible.length === 0 && <Text style={st.p}>Every background is hidden. Tap Edit list to show some.</Text>}
      </View>
      <Text style={st.small}>Previews look too dark? Refresh the screen.</Text>
      <View style={{height: 40}} />
    </>
  );

  return (
    <View style={st.wrap}>
      <View style={st.bar}>
        <Text style={st.title}>SuperCover</Text>
        <Btn primary label={busy ? 'Saving…' : 'Save cover'} onPress={() => save(false)} />
        <Btn label="Close" onPress={() => PluginManager.closePluginView()} />
      </View>
      <View style={[st.row, {borderBottomWidth: 1, borderColor: '#999999', paddingBottom: 8}]}>
        <Text style={st.label}>File </Text>
        <TextInput
          value={name}
          onChangeText={s => {
            setName(s);
            setNameEdited(true);
          }}
          showSoftInputOnFocus
          style={[st.input, {flex: 1, marginRight: 8, minHeight: 48}]}
        />
        <Text style={st.label}>.png in {shown(cfg.folder)}</Text>
        <Btn small label="Change" onPress={() => setScreen('folder')} />
      </View>
      {confirm ? (
        <View style={[st.row, st.confirm]}>
          <Text style={[st.p, {flex: 1, marginBottom: 0}]}>{shown(confirm)} already exists.</Text>
          <Btn small on label="Replace it" onPress={() => save(true)} />
          <Btn small label="Keep it" onPress={() => setConfirm('')} />
        </View>
      ) : null}
      {msg ? <Text style={[st.p, st.status]}>{msg}</Text> : null}

      {wide ? (
        <>
          {top}
          {options}
          <ScrollView style={{flex: 1}}>{grid}</ScrollView>
        </>
      ) : (
        <ScrollView style={{flex: 1}} keyboardShouldPersistTaps="handled">
          {top}
          {options}
          {grid}
        </ScrollView>
      )}
    </View>
  );
}

const st = StyleSheet.create({
  wrap: {flex: 1, backgroundColor: '#ffffff', paddingHorizontal: 28, paddingTop: 24, paddingBottom: 16},
  bar: {flexDirection: 'row', alignItems: 'center', marginBottom: 16},
  title: {fontSize: 34, fontWeight: '700', color: INK, flex: 1},
  h2: {fontSize: 24, fontWeight: '700', color: INK, marginBottom: 8, marginTop: 6},
  p: {fontSize: 21, color: INK, marginBottom: 10},
  tip: {fontSize: 20, color: INK, borderWidth: 2, borderColor: INK, borderRadius: 10, padding: 12, marginBottom: 14},
  path: {fontSize: 24, fontWeight: '600', color: INK, marginBottom: 10},
  label: {fontSize: 20, color: INK, fontWeight: '600', marginBottom: 4, marginRight: 8},
  input: {minHeight: 56, fontSize: 22, borderWidth: 2, borderColor: INK, borderRadius: 10, paddingHorizontal: 12, color: INK},
  row: {flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', marginBottom: 8},
  grid: {flexDirection: 'row', flexWrap: 'wrap'},
  btn: {borderWidth: 2, borderColor: INK, borderRadius: 10, paddingHorizontal: 18, paddingVertical: 10, marginLeft: 10, minHeight: 52, justifyContent: 'center'},
  btnSmall: {paddingHorizontal: 12, paddingVertical: 6, minHeight: 44, marginLeft: 0, marginRight: 8, marginBottom: 4},
  btnText: {fontSize: 21, color: INK, fontWeight: '600'},
  swName: {fontSize: 19, color: INK, marginTop: 4},
  tick: {position: 'absolute', right: 4, top: 4, width: 36, height: 36, borderWidth: 2, borderColor: INK, borderRadius: 18, alignItems: 'center', justifyContent: 'center'},
  folderRow: {minHeight: 64, justifyContent: 'center', borderBottomWidth: 1, borderColor: '#bbbbbb'},
  folderText: {fontSize: 23, color: INK},
  confirm: {borderWidth: 2, borderColor: INK, borderRadius: 10, padding: 8, marginTop: 8},
  status: {marginTop: 8, marginBottom: 0},
  small: {fontSize: 17, color: INK},
  optLabel: {width: 130, marginBottom: 0},
});
