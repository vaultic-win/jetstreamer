//! Select only the sealed output of epoch 146's exact, independently booked relink.
use super::*;

#[cfg(publication_epoch146_relink_v7)]
pub(crate) const UPLOADER_SOURCE: &str = "a066c5f204534410ab3ac9d4ce702e8a4ca2bf1a";
#[cfg(publication_epoch146_relink_v7)]
const RECIPE: &str =
    "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-20261203-v10.1MpnMqUb";
#[cfg(publication_epoch146_relink_v7)]
const PLAN_SHA: &str = "44603b2dcb30ba4c738dd45f866ceb7de7e04460dff24ba6ed4ac7e22b6192a6";
#[cfg(publication_epoch146_relink_v7)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v6.service";
#[cfg(publication_epoch146_relink_v7)]
const UPLOADER_DIR: &str = "uploader-v7";
#[cfg(any(
    publication_epoch146_relink_v7,
    publication_epoch146_relink_v10,
    publication_epoch146_relink_v11,
    publication_epoch146_relink_v12,
    publication_epoch146_relink_v13,
    publication_epoch146_relink_v14,
    publication_epoch146_relink_v15,
    publication_epoch146_relink_v16,
    publication_epoch146_relink_v17,
    publication_epoch146_relink_v18,
    publication_epoch146_relink_v19,
    publication_epoch146_relink_v20,
    publication_epoch146_relink_v21,
    publication_epoch146_relink_v22,
    publication_epoch146_relink_v23,
    publication_epoch146_relink_v24,
    publication_epoch146_relink_v25,
    publication_epoch146_relink_v26,
    publication_epoch146_relink_v27,
    publication_epoch146_relink_v28,
    publication_epoch146_relink_v29,
    publication_epoch146_relink_v30,
    publication_epoch146_relink_v31,
    publication_epoch146_relink_v32,
    publication_epoch146_relink_v33,
    publication_epoch146_relink_v34,
    publication_epoch146_relink_v35,
    publication_epoch146_relink_v36,
    publication_epoch146_relink_v37
))]
const TESTS: &[&str] = &[
    "current_reader::tests::",
    "fleet::focused_foundation::tests::",
];

#[cfg(publication_epoch146_relink_v8)]
pub(crate) const UPLOADER_SOURCE: &str = "06fef8fefaaad67e243ea16d5c16788b3287c799";
#[cfg(publication_epoch146_relink_v8)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v8-20261203";
#[cfg(publication_epoch146_relink_v8)]
const PLAN_SHA: &str = "ebe0a2acdba841e8624eceedde0f86efb44d420b228bae08c09f4cb2b41df1ea";
#[cfg(publication_epoch146_relink_v8)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v8.service";
#[cfg(publication_epoch146_relink_v8)]
const UPLOADER_DIR: &str = "uploader-v8";

#[cfg(publication_epoch146_relink_v9)]
pub(crate) const UPLOADER_SOURCE: &str = "dd76d331b7aa7ae5a2465522f7104d3247f8c69d";
#[cfg(publication_epoch146_relink_v9)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v9-20261203";
#[cfg(publication_epoch146_relink_v9)]
const PLAN_SHA: &str = "d900d66aba35867339fd31d7e962dbffd91e2e4c03a829103ffcf065e708c49e";
#[cfg(publication_epoch146_relink_v9)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v9.service";
#[cfg(publication_epoch146_relink_v9)]
const UPLOADER_DIR: &str = "uploader-v9";

#[cfg(publication_epoch146_relink_v10)]
pub(crate) const UPLOADER_SOURCE: &str = "0991789eb92fd0d84160ee6711a82c848a486b8d";
#[cfg(publication_epoch146_relink_v10)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v10-20261203";
#[cfg(publication_epoch146_relink_v10)]
const PLAN_SHA: &str = "581b43b39ce38f3e4c9413b086022236dd033c432888eb797e19786f8ef6187d";
#[cfg(publication_epoch146_relink_v10)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v10.service";
#[cfg(publication_epoch146_relink_v10)]
const UPLOADER_DIR: &str = "uploader-v10";

#[cfg(publication_epoch146_relink_v11)]
pub(crate) const UPLOADER_SOURCE: &str = "354599df3cc94f3b9121f92f06651866441bf1bd";
#[cfg(publication_epoch146_relink_v11)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v11-20261203";
#[cfg(publication_epoch146_relink_v11)]
const PLAN_SHA: &str = "54b1876e634b3716f6bdbc2147ca4878e4e882c2f71137da39fa32d5c90028e0";
#[cfg(publication_epoch146_relink_v11)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v11.service";
#[cfg(publication_epoch146_relink_v11)]
const UPLOADER_DIR: &str = "uploader-v11";

#[cfg(publication_epoch146_relink_v12)]
pub(crate) const UPLOADER_SOURCE: &str = "67750c4f38b248019dec15f17882963511f3094c";
#[cfg(publication_epoch146_relink_v12)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v12-20261203";
#[cfg(publication_epoch146_relink_v12)]
const PLAN_SHA: &str = "998a94f95e17e6b37d7d2288523d1f7b8b3e85d33e3d6399a04f051d2541bf33";
#[cfg(publication_epoch146_relink_v12)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v12.service";
#[cfg(publication_epoch146_relink_v12)]
const UPLOADER_DIR: &str = "uploader-v12";

#[cfg(publication_epoch146_relink_v13)]
pub(crate) const UPLOADER_SOURCE: &str = "633ad97c77c97cce046275e4a46f448304350058";
#[cfg(publication_epoch146_relink_v13)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v13-20261203";
#[cfg(publication_epoch146_relink_v13)]
const PLAN_SHA: &str = "55c4a2535e9d5fef1d688bad2657e7e54706a5c7225f74be77442d0d251f7d14";
#[cfg(publication_epoch146_relink_v13)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v13.service";
#[cfg(publication_epoch146_relink_v13)]
const UPLOADER_DIR: &str = "uploader-v13";

#[cfg(publication_epoch146_relink_v14)]
pub(crate) const UPLOADER_SOURCE: &str = "2e3a1c91a502568b09fa26b1fb17fd620a4b551d";
#[cfg(publication_epoch146_relink_v14)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v14-20261203";
#[cfg(publication_epoch146_relink_v14)]
const PLAN_SHA: &str = "9f68d659be51c5fed59dec16175f69d9da9c088dcf864c0103174a8ff892de9a";
#[cfg(publication_epoch146_relink_v14)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v14.service";
#[cfg(publication_epoch146_relink_v14)]
const UPLOADER_DIR: &str = "uploader-v14";

#[cfg(publication_epoch146_relink_v15)]
pub(crate) const UPLOADER_SOURCE: &str = "fc6e49699704d1ff37b898f61a97376cd74a71eb";
#[cfg(publication_epoch146_relink_v15)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v15-20261203";
#[cfg(publication_epoch146_relink_v15)]
const PLAN_SHA: &str = "610f987933038ba228e9f0294c038dc3143ce95e3e0afeb12b4471ace66814a7";
#[cfg(publication_epoch146_relink_v15)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v15.service";
#[cfg(publication_epoch146_relink_v15)]
const UPLOADER_DIR: &str = "uploader-v15";

#[cfg(publication_epoch146_relink_v16)]
pub(crate) const UPLOADER_SOURCE: &str = "b762e0bbd8b00ef536c1e1370fdf9b6b8a2e328d";
#[cfg(publication_epoch146_relink_v16)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v16-20261203";
#[cfg(publication_epoch146_relink_v16)]
const PLAN_SHA: &str = "c1989746f91d9f8a5022cc5fb091b22e5e8ca665fb7723e3d582c50705a5a06a";
#[cfg(publication_epoch146_relink_v16)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v16.service";
#[cfg(publication_epoch146_relink_v16)]
const UPLOADER_DIR: &str = "uploader-v16";

#[cfg(publication_epoch146_relink_v17)]
pub(crate) const UPLOADER_SOURCE: &str = "b999ead85624b6a660eb8f3f46f71751a2a76fd2";
#[cfg(publication_epoch146_relink_v17)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v17-20261203";
#[cfg(publication_epoch146_relink_v17)]
const PLAN_SHA: &str = "e6304fe905c392fb608fde2bcbb6777b41cc51c93f7dac9efb7cf80962f5e9b5";
#[cfg(publication_epoch146_relink_v17)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v17.service";
#[cfg(publication_epoch146_relink_v17)]
const UPLOADER_DIR: &str = "uploader-v17";

#[cfg(publication_epoch146_relink_v18)]
pub(crate) const UPLOADER_SOURCE: &str = "388fb045289856bfc6098a5c4e4fe1550139320c";
#[cfg(publication_epoch146_relink_v18)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v18-20261203";
#[cfg(publication_epoch146_relink_v18)]
const PLAN_SHA: &str = "58aaebcc2406001fc6aea1e1f7a376571532a3e70cc0f49f0b1577020ae4259a";
#[cfg(publication_epoch146_relink_v18)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v18.service";
#[cfg(publication_epoch146_relink_v18)]
const UPLOADER_DIR: &str = "uploader-v18";

#[cfg(publication_epoch146_relink_v19)]
pub(crate) const UPLOADER_SOURCE: &str = "aef21629cd717d01b7db68d69caafe7ab6df66cf";
#[cfg(publication_epoch146_relink_v19)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v19-20261203";
#[cfg(publication_epoch146_relink_v19)]
const PLAN_SHA: &str = "a338838615856b56b47000db0ae969b1b3be271ad4c07ac0146d222a861ae630";
#[cfg(publication_epoch146_relink_v19)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v19.service";
#[cfg(publication_epoch146_relink_v19)]
const UPLOADER_DIR: &str = "uploader-v19";

#[cfg(publication_epoch146_relink_v20)]
pub(crate) const UPLOADER_SOURCE: &str = "de25a9f37969549b113ec1e08d970891fc5e474c";
#[cfg(publication_epoch146_relink_v20)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v20-20261203";
#[cfg(publication_epoch146_relink_v20)]
const PLAN_SHA: &str = "37ff1e1aa6ffdf8e76f3a8225b8904213d6a7135387ee5213dfd045f7bd3cdb3";
#[cfg(publication_epoch146_relink_v20)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v20.service";
#[cfg(publication_epoch146_relink_v20)]
const UPLOADER_DIR: &str = "uploader-v20";

#[cfg(publication_epoch146_relink_v21)]
pub(crate) const UPLOADER_SOURCE: &str = "17bf12ba4ae95bd60e0fb18386aa0110b4f47101";
#[cfg(publication_epoch146_relink_v21)]
const RECIPE: &str =
    "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v21-current-20261203";
#[cfg(publication_epoch146_relink_v21)]
const PLAN_SHA: &str = "2a62b15c2de4f483351f1f829f7c028c75cf0c9b1d3d9c42fe9ba4bfdbb1f3c4";
#[cfg(publication_epoch146_relink_v21)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v21.service";
#[cfg(publication_epoch146_relink_v21)]
const UPLOADER_DIR: &str = "uploader-v21";

#[cfg(publication_epoch146_relink_v22)]
pub(crate) const UPLOADER_SOURCE: &str = "1dd3b96aa7104f00614d093f0b30bc36a5138b47";
#[cfg(publication_epoch146_relink_v22)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v22-20261203";
#[cfg(publication_epoch146_relink_v22)]
const PLAN_SHA: &str = "5f53d6a8e9f479fa99966a656d50e822894f47897553406255539fde1f036eb1";
#[cfg(publication_epoch146_relink_v22)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v22.service";
#[cfg(publication_epoch146_relink_v22)]
const UPLOADER_DIR: &str = "uploader-v22";

#[cfg(publication_epoch146_relink_v23)]
pub(crate) const UPLOADER_SOURCE: &str = "7c046095b99e031c4ed0ef21268ee9067e11e2cf";
#[cfg(publication_epoch146_relink_v23)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v23-20261203";
#[cfg(publication_epoch146_relink_v23)]
const PLAN_SHA: &str = "1104a27f7a0e8d85992d018973f453a7dcbbb63ac206f99c71f7a419d9366f50";
#[cfg(publication_epoch146_relink_v23)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v23.service";
#[cfg(publication_epoch146_relink_v23)]
const UPLOADER_DIR: &str = "uploader-v23";

#[cfg(publication_epoch146_relink_v24)]
pub(crate) const UPLOADER_SOURCE: &str = "917bd084b23e9f0e18eb119ca3748959da508a0c";
#[cfg(publication_epoch146_relink_v24)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v24-20261203";
#[cfg(publication_epoch146_relink_v24)]
const PLAN_SHA: &str = "f34b59cb2fecaa944b739a175bc79e0a323e903eea454e095a7225c12167338c";
#[cfg(publication_epoch146_relink_v24)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v24.service";
#[cfg(publication_epoch146_relink_v24)]
const UPLOADER_DIR: &str = "uploader-v24";

#[cfg(publication_epoch146_relink_v25)]
pub(crate) const UPLOADER_SOURCE: &str = "08797b9e28f6942c4c7a9b18120c7246cbde2ca2";
#[cfg(publication_epoch146_relink_v25)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v25-20261203";
#[cfg(publication_epoch146_relink_v25)]
const PLAN_SHA: &str = "882dfeeae28d9133c1dc1612c726ced4d9255f82c70d44a71e1bedde5f7861d6";
#[cfg(publication_epoch146_relink_v25)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v25.service";
#[cfg(publication_epoch146_relink_v25)]
const UPLOADER_DIR: &str = "uploader-v25";

#[cfg(publication_epoch146_relink_v26)]
pub(crate) const UPLOADER_SOURCE: &str = "eafa488935e1212738b4349bd3f50ff97c0c9591";
#[cfg(publication_epoch146_relink_v26)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v26-20261203";
#[cfg(publication_epoch146_relink_v26)]
const PLAN_SHA: &str = "eb3fa58cbb5b4efbe4afe6eefd77cb97e48cfda4bde86f10a64908c1f2f81f29";
#[cfg(publication_epoch146_relink_v26)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v26.service";
#[cfg(publication_epoch146_relink_v26)]
const UPLOADER_DIR: &str = "uploader-v26";

#[cfg(publication_epoch146_relink_v27)]
pub(crate) const UPLOADER_SOURCE: &str = "ec3c3cfb6fc05ff5fa66442c3735c1a1382ce924";
#[cfg(publication_epoch146_relink_v27)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v27-20261203";
#[cfg(publication_epoch146_relink_v27)]
const PLAN_SHA: &str = "0587f4bc0ded030f9af18c98d2e4abd74ccffd2b394e5d78c879d13f759ce295";
#[cfg(publication_epoch146_relink_v27)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v27.service";
#[cfg(publication_epoch146_relink_v27)]
const UPLOADER_DIR: &str = "uploader-v27";

#[cfg(publication_epoch146_relink_v28)]
pub(crate) const UPLOADER_SOURCE: &str = "671a376fcd36bcf9226d237a77679aa18070b594";
#[cfg(publication_epoch146_relink_v28)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v28-20261203";
#[cfg(publication_epoch146_relink_v28)]
const PLAN_SHA: &str = "3f75085352674c91b5d728b654d0b1f8d3b292833170b8da676fa3a81ae4611d";
#[cfg(publication_epoch146_relink_v28)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v28.service";
#[cfg(publication_epoch146_relink_v28)]
const UPLOADER_DIR: &str = "uploader-v28";

#[cfg(publication_epoch146_relink_v29)]
pub(crate) const UPLOADER_SOURCE: &str = "4671ca9d804bb94968953067e3db0cd537a479d2";
#[cfg(publication_epoch146_relink_v29)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v29-20261203";
#[cfg(publication_epoch146_relink_v29)]
const PLAN_SHA: &str = "3e154c08c5f57e6827d49205df6e090c94f161c005f55b275bb9f9d8aac78694";
#[cfg(publication_epoch146_relink_v29)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v29.service";
#[cfg(publication_epoch146_relink_v29)]
const UPLOADER_DIR: &str = "uploader-v29";

#[cfg(publication_epoch146_relink_v30)]
pub(crate) const UPLOADER_SOURCE: &str = "f924d9ea493882bbee7ad5ef39bdf18b633214e3";
#[cfg(publication_epoch146_relink_v30)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v30-20261203";
#[cfg(publication_epoch146_relink_v30)]
const PLAN_SHA: &str = "92d942b9fad3c48584077955a41cac3431c998364bc561f19e89bf624c6c5be6";
#[cfg(publication_epoch146_relink_v30)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v30.service";
#[cfg(publication_epoch146_relink_v30)]
const UPLOADER_DIR: &str = "uploader-v30";

#[cfg(publication_epoch146_relink_v31)]
pub(crate) const UPLOADER_SOURCE: &str = "cad84f7b8371c6a52e299f897eb3de66095ca001";
#[cfg(publication_epoch146_relink_v31)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v31-20261203";
#[cfg(publication_epoch146_relink_v31)]
const PLAN_SHA: &str = "a82074e239f1711893785ed7ede18961aef6e193cfb4242317692a204327bad6";
#[cfg(publication_epoch146_relink_v31)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v31.service";
#[cfg(publication_epoch146_relink_v31)]
const UPLOADER_DIR: &str = "uploader-v31";

#[cfg(publication_epoch146_relink_v32)]
pub(crate) const UPLOADER_SOURCE: &str = "655fe13dc7e08e1d11768115fe8ac8d18337bf70";
#[cfg(publication_epoch146_relink_v32)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v32-20261203";
#[cfg(publication_epoch146_relink_v32)]
const PLAN_SHA: &str = "df1c61506861a648e887cce1a6e4f940421c32730f08b9b6d229bc3178c2e430";
#[cfg(publication_epoch146_relink_v32)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v32.service";
#[cfg(publication_epoch146_relink_v32)]
const UPLOADER_DIR: &str = "uploader-v32";

#[cfg(publication_epoch146_relink_v33)]
pub(crate) const UPLOADER_SOURCE: &str = "32919f112b5dc0ec666ee19295b97564c06dcf93";
#[cfg(publication_epoch146_relink_v33)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v33-20261203";
#[cfg(publication_epoch146_relink_v33)]
const PLAN_SHA: &str = "746d28a0b5a81e4ae2ecd73c926c63fb8df33e23d9e506bd2ec50edcdd5ccf38";
#[cfg(publication_epoch146_relink_v33)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261203-v33.service";
#[cfg(publication_epoch146_relink_v33)]
const UPLOADER_DIR: &str = "uploader-v33";

#[cfg(publication_epoch146_relink_v34)]
pub(crate) const UPLOADER_SOURCE: &str = "a2f8c0aef0acebf0ad910442a0c6afe34e3267eb";
#[cfg(publication_epoch146_relink_v34)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v34-20261204";
#[cfg(publication_epoch146_relink_v34)]
const PLAN_SHA: &str = "f7961b2e38552df9e807c1fd635157e80b7495869f0cb89aa567529bc22216a2";
#[cfg(publication_epoch146_relink_v34)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261204-v34.service";
#[cfg(publication_epoch146_relink_v34)]
const UPLOADER_DIR: &str = "uploader-v34";

#[cfg(publication_epoch146_relink_v35)]
pub(crate) const UPLOADER_SOURCE: &str = "f789d0ee5cfc70fb418a055b78fecc59de4b4089";
#[cfg(publication_epoch146_relink_v35)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v35-20261204";
#[cfg(publication_epoch146_relink_v35)]
const PLAN_SHA: &str = "18cd472f178c080bca0fe4c2883f59dcebcc5a89bc25091e7641b3e0c60135a3";
#[cfg(publication_epoch146_relink_v35)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261204-v35.service";
#[cfg(publication_epoch146_relink_v35)]
const UPLOADER_DIR: &str = "uploader-v35";

#[cfg(publication_epoch146_relink_v36)]
pub(crate) const UPLOADER_SOURCE: &str = "1bb2ee1a58cb540f7ff0c5d50b279ab9bf5e530a";
#[cfg(publication_epoch146_relink_v36)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v36-20261204";
#[cfg(publication_epoch146_relink_v36)]
const PLAN_SHA: &str = "58a4ede4c5280334359211f33123edd9fd031084fd52af96d07c99d3063d2eae";
#[cfg(publication_epoch146_relink_v36)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261204-v36.service";
#[cfg(publication_epoch146_relink_v36)]
const UPLOADER_DIR: &str = "uploader-v36";

#[cfg(publication_epoch146_relink_v37)]
pub(crate) const UPLOADER_SOURCE: &str = "1bed1cedbd765a33415c9ad414843910d4ea1c73";
#[cfg(publication_epoch146_relink_v37)]
const RECIPE: &str = "/home/sol/.jetstreamer-private/anza-146-uploader-current-relink-v37-20261204";
#[cfg(publication_epoch146_relink_v37)]
const PLAN_SHA: &str = "192fcae45d78bc706135a7807a52b118225fae98a39f5827e8822622191f9cc6";
#[cfg(publication_epoch146_relink_v37)]
const LINK_UNIT: &str = "horizon-control-archive146-relink-20261204-v37.service";
#[cfg(publication_epoch146_relink_v37)]
const UPLOADER_DIR: &str = "uploader-v37";

#[cfg(any(publication_epoch146_relink_v8, publication_epoch146_relink_v9))]
const TESTS: &[&str] = &[
    "current_reader::tests::",
    "fleet::focused_foundation::tests::",
    "current_reader::staged263::tests::",
];

fn hex_id(value: &str, length: usize) -> bool {
    value.len() == length
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn result_pin(qualified: &Value) -> Result<Bound> {
    let output = Path::new(RECIPE).join("output");
    let uploader = &qualified["results"]["jetstreamer-r2"];
    let original = fixed(output.join("jetstreamer-r2"), string(uploader, "sha256")?);
    ensure!(
        qualified["schema"] == "horizon-146-uploader-relink-result-v1"
            && qualified["source"] == UPLOADER_SOURCE
            && qualified["plan"]["path"] == json!(Path::new(RECIPE).join("RESUME_PLAN.json"))
            && qualified["plan"]["sha256"] == PLAN_SHA
            && qualified["production_started"] == false
            && qualified["publication_authorized"] == false
            && qualified["recorded_unix_seconds"]
                .as_u64()
                .is_some_and(|v| v > 0)
            && uploader["path"] == json!(original.path)
            && custody::is_digest(&original.sha256)
            && num(uploader, "bytes")? > 0
            && qualified["focused_tests"]
                .as_object()
                .is_some_and(|fields| fields.len() == TESTS.len())
            && TESTS
                .iter()
                .all(|key| qualified["focused_tests"][*key]
                    .as_str()
                    .is_some_and(|log| log.lines().any(|line| {
                        line.starts_with("test result: ok. ")
                            && line.contains(" passed; 0 failed")
                            && !line.starts_with("test result: ok. 0 passed")
                    }))),
        "different exact epoch 146 relink result"
    );
    Ok(original)
}

fn successful_relink(exit: &Value, result_sha: &str, qualified: &Value) -> Result<()> {
    let event = &exit["pid1"];
    let started = &exit["pid1_start"];
    let invocation = string(exit, "invocation")?;
    let boot = string(exit, "boot")?;
    let micros = |row: &Value| -> Result<u64> { Ok(string(row, "__REALTIME_TIMESTAMP")?.parse()?) };
    let began = micros(started)?;
    let ended = micros(event)?;
    let result_second = num(qualified, "recorded_unix_seconds")?;
    ensure!(
        exit["schema"] == "horizon-146-uploader-relink-terminal-v1"
            && exit["unit"] == LINK_UNIT
            && exit["exit"] == 0
            && exit["producer_drained"] == true
            && exit["publication_authorized"] == false
            && hex_id(invocation, 32)
            && hex_id(boot, 32)
            && exit["plan"] == qualified["plan"]
            && exit["result"]["path"] == json!(Path::new(RECIPE).join("output/LINK_RESULT.json"))
            && exit["result"]["sha256"] == result_sha
            && began < ended
            && began / 1_000_000 <= result_second
            && result_second <= ended / 1_000_000
            && started["MESSAGE_ID"] == "39f53479d3a045ac8e11786248231fbf"
            && event["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && [started, event].iter().all(|row| row["UNIT"] == LINK_UNIT
                && row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["_BOOT_ID"] == boot
                && row["INVOCATION_ID"] == invocation
                && row["__CURSOR"]
                    .as_str()
                    .is_some_and(|value| !value.is_empty())),
        "epoch 146 requires its exact successful relink and drained invocation"
    );
    Ok(())
}

fn sealed_member(seal: &Value, directory: &Path, name: &str, mode: &str) -> Result<Bound> {
    let mut matching = seal["members"]
        .as_array()
        .context("missing uploader package members")?
        .iter()
        .filter(|row| row["name"] == name);
    let member = matching
        .next()
        .with_context(|| format!("missing uploader member {name}"))?;
    ensure!(
        matching.next().is_none() && member["mode"] == mode,
        "different uploader member {name}"
    );
    let path = directory.join(name);
    let pin = bound(&path)?;
    ensure!(
        pin.sha256 == string(member, "sha256")?
            && fs::metadata(path)?.len() == num(member, "bytes")?,
        "uploader member does not match its seal: {name}"
    );
    Ok(pin)
}

pub(crate) fn replacement_uploader() -> Result<Bound> {
    let directory = root().join(UPLOADER_DIR);
    let seal = bound(&directory.join("deployment-seal-receipt.json"))?.json()?;
    ensure!(
        seal["destination"] == json!(directory) && seal["publication_authorized"] == false,
        "different {UPLOADER_DIR} deployment"
    );
    let plan = sealed_member(&seal, &directory, "RESUME_PLAN.json", "0444")?;
    ensure!(plan.sha256 == PLAN_SHA, "different sealed relink plan");
    let result = sealed_member(&seal, &directory, "LINK_RESULT.json", "0444")?;
    let exit = sealed_member(&seal, &directory, "UPLOADER_RETRY_EXIT.json", "0444")?;
    let qualified = result.json()?;
    let original = result_pin(&qualified)?;
    successful_relink(&exit.json()?, &result.sha256, &qualified)?;
    let uploader = sealed_member(&seal, &directory, "jetstreamer-r2", "0555")?;
    ensure!(
        uploader.sha256 == original.sha256
            && fs::metadata(&uploader.path)?.len()
                == num(&qualified["results"]["jetstreamer-r2"], "bytes")?,
        "sealed executable differs from the terminal relink result"
    );
    uploader.binary()?;
    Ok(uploader)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_link_unit_and_result_are_required() -> Result<()> {
        let recipe = Path::new(RECIPE);
        let plan = json!({"path":recipe.join("RESUME_PLAN.json"),"sha256":PLAN_SHA});
        let invocation = "a".repeat(32);
        let boot = "b".repeat(32);
        let result_sha = "c".repeat(64);
        let event = |message, micros| {
            json!({
                "MESSAGE_ID":message,"_PID":"1","_UID":"0","_BOOT_ID":boot,
                "INVOCATION_ID":invocation,"UNIT":LINK_UNIT,"__CURSOR":"cursor",
                "__REALTIME_TIMESTAMP":micros
            })
        };
        let tests: serde_json::Map<String, Value> = TESTS
            .iter()
            .map(|name| {
                (
                    name.to_string(),
                    json!("test result: ok. 1 passed; 0 failed"),
                )
            })
            .collect();
        let mut qualified = json!({
            "schema":"horizon-146-uploader-relink-result-v1","source":UPLOADER_SOURCE,"plan":plan,
            "publication_authorized":false,"production_started":false,"recorded_unix_seconds":100,
            "results":{"jetstreamer-r2":{"path":recipe.join("output/jetstreamer-r2"),"sha256":"d".repeat(64),"bytes":512}},
            "focused_tests":tests,
        });
        let mut terminal = json!({
            "schema":"horizon-146-uploader-relink-terminal-v1","unit":LINK_UNIT,"exit":0,
            "producer_drained":true,"publication_authorized":false,"invocation":invocation,"boot":boot,
            "pid1":event("7ad2d189f7e94e70a38c781354912448","102000000"),
            "pid1_start":event("39f53479d3a045ac8e11786248231fbf","99000000"),
            "plan":plan, "result":{"path":recipe.join("output/LINK_RESULT.json"),"sha256":result_sha}
        });
        result_pin(&qualified)?;
        successful_relink(&terminal, &result_sha, &qualified)?;
        let mut failed = terminal.clone();
        failed["exit"] = json!(1);
        assert!(successful_relink(&failed, &result_sha, &qualified).is_err());
        let mut ignored = qualified.clone();
        ignored["focused_tests"][TESTS[0]] =
            json!("test result: ok. 0 passed; 0 failed; 1 ignored");
        assert!(result_pin(&ignored).is_err());
        terminal["pid1"]["INVOCATION_ID"] = json!("f".repeat(32));
        assert!(successful_relink(&terminal, &result_sha, &qualified).is_err());
        qualified["plan"]["sha256"] = json!("f".repeat(64));
        assert!(result_pin(&qualified).is_err());
        Ok(())
    }
}
