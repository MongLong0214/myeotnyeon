// New reenactment places (factory/runbooks/REENACT.md): one file per place, places/<name>.tsx exporting `place: SetDef`;
// register it here with ONE line `<name>:<import>,` and add library.json kit.sets.<name> + the schema enum (selftest checks all three).
import type {SetDef} from '../Kit3';
import {place as place_saltfarm} from './saltfarm';
import {place as place_storehouse} from './storehouse';
import {place as place_train} from './train';
import {place as place_plaza} from './plaza';
import {place as place_traindoor} from './traindoor';
export const PLACES:Record<string,SetDef>={
 saltfarm:place_saltfarm,
 storehouse:place_storehouse,
 train:place_train,
 plaza:place_plaza,
 traindoor:place_traindoor,
};
