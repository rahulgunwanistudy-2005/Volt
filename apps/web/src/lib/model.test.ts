import {expect, test} from 'vitest';
import {compare, type Candidate, type Card, type Option, type Step} from './model';

const current: Candidate = {kind:'Keep',label:'Manual',minutes:'180',cost:'0',switching:'0',quality:3};
const challenger: Candidate = {kind:'Better',label:'Deck tool',minutes:'125',cost:'30',switching:'240',quality:3};
const step: Step = {id:'deck',title:'Deck',job:'Decks',owner:'Founder',audience:'Investor',volume:1,hourly:'60',
  quality:3,payback:3,measured:true,note:'Fictional',current,hand:{...current,kind:'By hand'},alternatives:[challenger]};
const toOption = (candidate: Candidate): Option => ({...candidate, hours_saved:null, value:null, blocked:null});
const card: Card = {step,options:[toOption(current),toOption(challenger)],winner:toOption(current),alternative:null,
  flip:null,confidence:'Estimate',caveat:'Fictional',explanation:[]};

test('volume changes the highest-value option past the strict threshold', () => {
  expect(compare(card,60,1,3).winner.kind).toBe('Keep');
  expect(compare(card,60,2,3).winner.kind).toBe('Keep');
  expect(compare(card,60,3,3).winner.kind).toBe('Better');
});
test('changing quality excludes otherwise high-value options', () => {
  card.step.alternatives[0].blocked = 'Data constraint';
  expect(compare(card,200,20,3).winner.kind).toBe('Keep');
  delete card.step.alternatives[0].blocked;
});
