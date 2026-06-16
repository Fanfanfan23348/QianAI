(function () {
  const q = (title, options) => ({ title, options });
  const o = (text, weights) => ({ text, weights });

  const questions = [
    q("下午到酒店后，你通常会怎么开始旅行？", [
      o("放下行李立刻出发，先完成一个重点景点", {pace:14, planning:10, popular:8, photography:6}),
      o("先找附近好吃的，边吃边决定下一站", {food:16, localLife:10, spontaneity:8}),
      o("先在酒店休息、刷会儿手机，傍晚再出门", {comfort:16, pace:-12, nightlife:8}),
      o("不去热门地标，先逛酒店周边的小街巷", {novelty:16, popular:-12, spontaneity:8})
    ]),
    q("晚上回酒店前，你更接近哪种状态？", [
      o("最好把白天排满，回去直接休息", {pace:18, physical:10, planning:8}),
      o("白天三四站，晚上还能逛商场或夜市", {pace:10, nightlife:10, planning:8}),
      o("白天只认真玩两个地方，晚上早点回去", {pace:-8, cultureDepth:12, comfort:8}),
      o("不设固定结束时间，累了就回酒店", {planning:-16, spontaneity:16})
    ]),
    q("朋友发来十几个景点，你第一步会怎么筛？", [
      o("评分和热门榜单", {popular:16, novelty:-6}),
      o("距离、开放时间和交通", {planning:16, practical:14}),
      o("照片是否好看", {photography:18, visual:12}),
      o("背后有没有独特故事", {history:14, cultureDepth:14})
    ]),
    q("如果需要爬坡四十分钟才能看到景色，你会？", [
      o("冲，越难到越值得", {physical:18, adventure:14}),
      o("看景色是否足够出片", {physical:6, photography:14}),
      o("找更轻松的替代点", {physical:-16, comfort:16}),
      o("看同行人的状态再决定", {social:10, flexibility:12})
    ]),
    q("到景点发现要排队四十分钟，你会？", [
      o("热门项目值得排", {popular:14, crowdTolerance:14}),
      o("最多接受二十分钟", {crowdTolerance:4, planning:8}),
      o("看到队伍就换地方", {crowdTolerance:-16, flexibility:12}),
      o("用预约和错峰尽量避免", {planning:16, crowdTolerance:-6})
    ]),
    q("哪类内容最容易让你停留更久？", [
      o("历史建筑和旧城故事", {history:18, cultureDepth:14}),
      o("山水、森林和开阔景观", {nature:18, visual:10}),
      o("市井、市场和地方生活", {localLife:18, food:8}),
      o("互动项目和新奇体验", {participation:16, novelty:10})
    ]),
    q("看到一家本地人很多的小店，你会？", [
      o("立刻加入，味道比环境重要", {food:18, localLife:14}),
      o("先看评价和招牌菜", {food:10, planning:8, practical:8}),
      o("拍照好看才考虑", {photography:12, food:6}),
      o("按原计划吃饭，不临时改变", {planning:14, flexibility:-10})
    ]),
    q("旅行照片对你有多重要？", [
      o("路线可以围绕机位安排", {photography:20, visual:14}),
      o("重要地点会认真拍", {photography:10}),
      o("随手记录，不影响游玩", {photography:2, spontaneity:6}),
      o("更想体验，几乎不拍", {photography:-14, participation:10})
    ]),
    q("晚上九点，同行人还想继续逛，你更可能？", [
      o("去夜市继续吃逛，晚一点没关系", {nightlife:16, food:12, social:8}),
      o("找一个夜景点，拍完再回酒店", {nightlife:14, photography:12}),
      o("我先回酒店洗澡刷手机", {nightlife:-16, comfort:14}),
      o("先坐下来休息，再看大家当时的状态", {flexibility:14, spontaneity:10})
    ]),
    q("天气突然下雨，你通常会？", [
      o("马上切换到室内备选", {weatherFlex:16, planning:12}),
      o("雨不大就继续原计划", {weatherFlex:6, physical:6}),
      o("专门寻找雨景和氛围", {weatherFlex:12, photography:12, novelty:8}),
      o("取消安排，回去休息", {weatherFlex:-12, comfort:12})
    ]),
    q("你更喜欢哪种讲解？", [
      o("关键事实，三分钟讲清楚", {practical:14, cultureDepth:-4}),
      o("完整历史脉络和细节", {history:14, cultureDepth:18}),
      o("当地传说和人物故事", {history:10, ethnic:10, visual:6}),
      o("不听讲解，自己感受", {spontaneity:10, cultureDepth:-10})
    ]),
    q("如果有一个没有太多评价的小众地点？", [
      o("越少人知道越想去", {novelty:20, popular:-14}),
      o("顺路就去看看", {novelty:8, flexibility:8}),
      o("需要可靠信息才去", {practical:12, novelty:-4}),
      o("优先成熟热门景点", {popular:18, novelty:-12})
    ]),
    q("同行人临时想改路线，你会？", [
      o("快速重排时间表", {planning:12, flexibility:10}),
      o("大家开心最重要，直接改", {social:14, flexibility:14}),
      o("坚持原计划，避免后面混乱", {planning:16, flexibility:-14}),
      o("各自行动，晚点会合", {social:-10, flexibility:10})
    ]),
    q("你更喜欢怎样认识地方文化？", [
      o("博物馆和专业展览", {history:16, cultureDepth:16}),
      o("民族村寨和非遗互动", {ethnic:18, participation:12}),
      o("老街、市场和本地生活", {localLife:18, urban:10}),
      o("建筑、空间和城市设计", {urban:16, photography:10})
    ]),
    q("旅行中的舒适度对你？", [
      o("只要值得，累一点没关系", {physical:14, comfort:-12}),
      o("动静结合最好", {physical:5, comfort:5}),
      o("必须有休息、少走路", {physical:-16, comfort:18}),
      o("取决于同行人和天气", {flexibility:12, social:8})
    ]),
    q("选择交通方式时，你更看重？", [
      o("最快到达", {pace:10, practical:12}),
      o("少换乘、最省心", {comfort:12, practical:10}),
      o("边走边看城市", {urban:14, physical:8}),
      o("路线特别也可以绕路", {novelty:10, planning:-6})
    ]),
    q("对于古镇，你更期待？", [
      o("经典建筑和历史背景", {history:16, cultureDepth:12}),
      o("慢慢闲逛和喝茶", {comfort:14, pace:-10}),
      o("小吃和当地生活", {food:14, localLife:14}),
      o("避开主街寻找安静角落", {novelty:12, popular:-10, photography:8})
    ]),
    q("看到临时演出或活动，你会？", [
      o("马上参与", {participation:16, social:12}),
      o("先看是否影响计划", {planning:12, participation:4}),
      o("站在旁边观察拍照", {photography:10, social:-4}),
      o("人太多就离开", {crowdTolerance:-14, popular:-8})
    ]),
    q("如果只有半天，你更倾向？", [
      o("完成三个经典地标", {pace:16, popular:14}),
      o("深度逛一个地方", {pace:-10, cultureDepth:16}),
      o("吃一顿好的，再附近走走", {food:16, comfort:10}),
      o("根据天气随机选择", {weatherFlex:14, spontaneity:14})
    ]),
    q("你通常如何保存旅行回忆？", [
      o("精修照片和视频", {photography:18, visual:12}),
      o("记录故事、知识和感受", {cultureDepth:14, history:8}),
      o("记住和谁一起、发生了什么", {social:14, participation:8}),
      o("不刻意记录，享受当下", {spontaneity:14, photography:-8})
    ]),
    q("哪种贵州体验最吸引你？", [
      o("喀斯特地貌和洞穴", {nature:14, adventure:16}),
      o("苗侗文化与非遗", {ethnic:20, cultureDepth:10}),
      o("酸汤、小吃和夜市", {food:20, nightlife:8}),
      o("老城建筑和城市街区", {urban:16, history:10})
    ]),
    q("攻略说早上七点人少景好，但你昨晚睡得很晚，你会？", [
      o("闹钟照响，按计划起床", {planning:12, photography:12, pace:8}),
      o("只有最想去的核心景点才值得早起", {popular:8, photography:6}),
      o("关掉闹钟，睡够了再出发", {comfort:16, pace:-8}),
      o("先设闹钟，醒来后再决定", {spontaneity:14, planning:-10})
    ]),
    q("你更喜欢独自还是结伴探索？", [
      o("人多热闹，一起行动", {social:18}),
      o("两三个人最合适", {social:8, comfort:5}),
      o("喜欢独自掌控节奏", {social:-16, planning:6}),
      o("可以中途分开再会合", {social:-4, flexibility:14})
    ]),
    q("旅行预算有限时，你会优先保留？", [
      o("最知名的核心景点", {popular:14, practical:8}),
      o("最想吃的地方", {food:18}),
      o("独特且免费的城市空间", {urban:12, novelty:12, practical:10}),
      o("能留下最好照片的体验", {photography:18})
    ]),
    q("一条好路线最重要的是？", [
      o("时间准确、少走回头路", {planning:20, practical:16}),
      o("每一站都有惊喜", {novelty:16, spontaneity:10}),
      o("强度合适、大家都舒服", {comfort:18, social:10}),
      o("能代表这座城市的味道", {localLife:14, cultureDepth:12, food:8})
    ])
  ];

  const personas = [
    ["RUSH","贵阳暴走特种兵",{pace:92,physical:78,planning:72,popular:68}],
    ["CHIL","黔灵山长椅哲学家",{pace:20,comfort:92,nature:72,physical:28}],
    ["FOOD","青云市集干饭王",{food:96,localLife:88,nightlife:68}],
    ["SOUP","酸汤续命研究员",{food:92,cultureDepth:70,localLife:76}],
    ["MIAO","苗寨串门体质",{ethnic:96,participation:76,social:66}],
    ["SNAP","甲秀楼机位雷达",{photography:96,visual:88,urban:72}],
    ["WILD","黔山野路玩家",{adventure:94,nature:88,physical:82}],
    ["CAVE","喀斯特洞穴人",{adventure:82,nature:90,novelty:76}],
    ["NITE","贵阳夜生活永动机",{nightlife:96,social:78,food:70}],
    ["HIDE","贵州秘境隐身客",{novelty:96,popular:12,social:30}],
    ["HYPE","热榜景点收割机",{popular:96,pace:72,planning:68}],
    ["LORE","老城故事考据员",{history:94,cultureDepth:96,urban:66}],
    ["CITY","贵阳城市漫游体",{urban:94,localLife:78,physical:58}],
    ["ROAM","随机路线流浪者",{spontaneity:94,planning:18,flexibility:88}],
    ["PLAN","行程表格恐怖分子",{planning:98,practical:90,flexibility:30}],
    ["FLEX","临时改道天选之人",{flexibility:96,weatherFlex:90,planning:42}],
    ["SOLO","一人游自由体",{social:10,spontaneity:72,novelty:68}],
    ["CREW","贵州饭搭子召集人",{social:96,food:74,participation:76}],
    ["HILL","上坡也要去的人",{physical:96,nature:76,adventure:82}],
    ["REST","景区长椅常驻人口",{comfort:96,physical:12,pace:20}],
    ["VIEW","风景大片生产者",{visual:96,nature:82,photography:78}],
    ["TOWN","古镇缓慢生活派",{pace:22,history:72,localLife:78,comfort:82}],
    ["RAIN","贵州雨天漫游者",{weatherFlex:96,flexibility:82,photography:68}],
    ["LUCK","走哪算哪幸运玩家",{spontaneity:98,planning:10,novelty:76}]
  ].map(([code,name,prototype]) => ({code,name,prototype}));

  const interpretations = {
    RUSH: "恭喜，你是把年假过成拉练、把景区当成任务点的贵阳暴走特种兵。别人旅行是换个地方生活，你旅行是换个地方冲刺。清晨的闹钟不是提醒，而是发令枪；一天只去三个景点，会让你产生“来都来了却没来完”的战略焦虑。你并非不知疲倦，只是擅长把疲倦延迟到回酒店以后统一结算。你的旅行信条有两条：一、能早起解决的问题绝不留给排队；二、地图上的距离只是对意志力的礼貌询问。",
    CHIL: "恭喜，你是黔灵山长椅哲学派的重要成员。别人研究如何在一天内多看几个景点，你研究哪一张长椅的树荫更完整、哪一杯茶能把下午无限延长。你不是行动迟缓，而是拒绝让旅行沦为异地打卡劳动。对你而言，真正的风景往往发生在计划之外：一阵风、一群闲聊的人，或者一只完全不在乎游客评价的猴子。你的旅行智慧是：走得慢不代表到得少，只是把别人匆匆路过的部分也算进了旅程。",
    FOOD: "恭喜，你是青云市集干饭王，也是用味觉绘制城市地图的人。别人问贵阳有什么景点，你先问酸汤哪家正、丝娃娃蘸水够不够香。景点在你眼里不是终点，而是两顿饭之间帮助消化的过渡区域。你对“来都来了”最真诚的理解，就是菜单上的招牌菜都应该拥有一次被尊重的机会。你不是贪吃，而是坚信一座城市最诚实的历史从来不只写在博物馆里，也写在油锅、汤底和本地人排队的小店门口。",
    SOUP: "恭喜，你是酸汤续命研究员，拥有把一顿饭吃成田野调查的严谨精神。普通游客只分好吃与不好吃，你却能从酸度、香气、蘸水和锅底层次中读出一整套贵州风土。你不是在找餐厅，而是在寻找能够让灵魂重新开机的那一锅。面对消费主义制造的精致套餐，你通常保持学术怀疑；面对一碗冒着热气的酸汤，你愿意暂时相信世界。你的核心理论是：旅行可以没有纪念品，但不能没有一顿多年后想起来还会咽口水的饭。",
    MIAO: "恭喜，你是苗寨串门体质，天生具备把“参观”升级为“参与”的能力。别人站在远处拍银饰和吊脚楼，你更想知道歌怎么唱、饭怎么做、节日为什么这样过。你不是社交过量，而是明白文化从来不是摆在玻璃柜里的标本，它需要在人与人的往来中才真正活起来。只要氛围合适，你能从陌生游客迅速进化成临时寨友。你的旅行原则是：看见一种生活只是抵达，愿意坐下来听、学一点、聊几句，才算真正来过。",
    SNAP: "恭喜，你是甲秀楼机位雷达，能够在普通街角识别出尚未被大众发现的封面潜力。别人看天气只关心下不下雨，你还要研究云层、光线方向和日落时刻；别人说绕路十分钟不值得，你已经完成了构图。你不是活在镜头里，而是比多数人更认真地观察世界。只是偶尔也要记得，最佳机位不一定在攻略标注的位置，最好的照片也可能来自旅伴毫无准备的一次回头。你的旅行定律是：路可以多走，电量不能低于百分之二十。",
    WILD: "恭喜，你是黔山野路玩家，对铺装道路保持礼貌，对未知岔路保持热情。别人看到上坡先计算体力，你看到上坡会自动脑补山顶风景；别人担心鞋会不会脏，你担心路线是不是还不够野。你并非刻意追求艰苦，只是城市里过度平整的生活无法满足你的生命感。山风、碎石和突然出现的开阔视野，才是你理解自由的方式。你的底线很清楚：可以累，可以晒，可以回程腿软，但不能把真正想看的风景留在“下次再说”。",
    CAVE: "恭喜，你是喀斯特洞穴人，对地表世界维持基本尊重，对地下奇观抱有真正热情。别人旅行追日出日落，你愿意进入一片没有阳光的地方，看时间如何用千万年雕刻岩石。你喜欢的不是单纯的黑暗，而是那些无法被城市复制的尺度、回声和神秘感。常规景点越成熟，你越容易怀疑惊喜已经被提前包装；洞穴里每一次转弯，却仍保留着未知。你的旅行哲学是：人生偶尔需要往深处走，因为答案不一定都在光线最好的地方。",
    NITE: "恭喜，你是贵阳夜生活永动机，白天只是系统预热，入夜才正式加载人格。别人晚上九点开始找回酒店的路，你开始判断下一站该是夜市、街区还是夜景。你不是作息混乱，而是敏锐地发现许多城市白天展示秩序，夜晚才暴露性格。霓虹、摊位、人声和一顿临时加餐，共同构成你的城市观察课。你的能量守恒定律与众不同：白天走累的体力，会在听到“附近还有个夜市”时被神秘地重新释放。",
    HIDE: "恭喜，你是贵州秘境隐身客，对热门榜单有一种训练有素的逆反。一个地方越被所有人推荐，你越想知道它旁边那条没人拐进去的小路通向哪里。你不是故意小众，而是不愿把旅行变成复制别人的照片和感受。比起被设计好的惊叹，你更珍惜未经预告的发现：安静的村落、无名的观景台、只有本地人在坐的小店。你的旅行信条是：真正属于自己的路线，往往不会出现在首页前三条攻略里。",
    HYPE: "恭喜，你是热榜景点收割机，拥有对城市核心内容进行高效验收的强大能力。别人嘲笑热门景点人多，你明白它们能成为热门通常有其基本功。你不是盲目跟风，而是拒绝花钱花时间来到一座城市，却对它最具代表性的部分一无所知。排行榜在你手里不是命令，而是一份经过群众测试的风险控制报告。你的旅行原则十分务实：经典可以吐槽，但必须先亲自看过；照片可以相似，但记忆必须由自己盖章。",
    LORE: "恭喜，你是老城故事考据员，无法满足于“这里很有历史”这种信息含量接近于零的介绍。别人看一栋老建筑只看外观，你想知道谁建的、为什么建、后来发生过什么。你不是旅行时爱上课，而是不愿让城市只剩一层漂亮表皮。对你而言，故事不是景点的附赠品，而是让砖瓦、街巷和地名重新获得生命的钥匙。你的旅行定律是：拍下建筑只能证明到过，弄明白它为何在这里，才算真正见过。",
    CITY: "恭喜，你是贵阳城市漫游体，擅长在没有景区大门的地方发现城市本身。天桥、菜场、旧街、社区和一段有坡度的人行道，在你眼里都可能比标准化景点更有内容。你不是漫无目的，而是把城市当成一篇可以步行阅读的长文章。你愿意观察当地人怎样买菜、通勤、聊天和消磨时间，因为这些细节比宣传册更接近一座城市的真实语气。你的旅行原则是：地标负责证明你来过，街巷负责告诉你这里如何生活。",
    ROAM: "恭喜，你是随机路线流浪者，日程表在你手里通常只能存活到早餐结束。你相信身体比攻略更会选择方向：哪条街看起来有意思就往哪走，哪家店闻起来很香就先进去。你不是毫无计划，而是把计划的决定权交给现场。对很多人来说，变化意味着失控；对你来说，变化才证明旅行真的正在发生。你的风险是偶尔错过必看项目，你的奖励则是经常得到无法提前搜索、也无法原样复制的故事。",
    PLAN: "恭喜，你是行程表格恐怖分子，也是混乱世界里最后一位时间秩序守护者。别人把攻略收藏进文件夹后再也不看，你已经核对开放时间、交通耗时、预约入口和雨天备选。你不是控制欲强，只是不愿把珍贵假期交给“到时候再说”这五个危险的字。旅伴可能嘴上嫌你的表格细，真正遇到闭馆、堵车或临时下雨时，却会迅速回到你的组织怀抱。你的旅行真理是：自由不是没有计划，而是计划充分以后仍然拥有选择。",
    FLEX: "恭喜，你是临时改道天选之人，能够在计划崩塌时保持一种令人嫉妒的从容。下雨、堵车、闭馆、旅伴睡过头，在别人眼里是事故，在你眼里只是路线刷新。你不是没有原则，而是把“今天玩得开心”放在“必须执行原方案”之前。你的厉害之处不在于永远选对，而在于很少让一次变化毁掉整天心情。你的旅行哲学是：地图可以重算，景点可以替换，真正不能浪费的是已经出发的这一天。",
    SOLO: "恭喜，你是一人游自由体，已经掌握不召开会议也能立即决定下一站的先进旅行制度。想早起就早起，想坐两个小时就坐两个小时，不必解释为什么突然对一条旧巷产生兴趣。你不是不合群，而是珍惜那种完全按照自己感受调整节奏的清醒。独自旅行让你既是游客、领队，也是唯一需要被照顾的旅伴。你的旅行原则是：一个人并不等于孤单，它只是把所有“我们接下来去哪”的讨论，缩短成一个念头和一次转身。",
    CREW: "恭喜，你是贵州饭搭子召集人，拥有把陌生路线迅速组织成集体记忆的能力。对你来说，风景好不好固然重要，但和谁一起笑、一起迷路、一起多点一道菜，往往更值得记住。你不是必须依赖人群，而是擅长让快乐通过分享产生复利。旅行中的你可能是气氛组、协调员，也可能是那个永远问“还有谁要加菜”的人。你的核心信念是：一个人能吃到的种类有限，一群人可以把整张菜单变成团队项目。",
    HILL: "恭喜，你是上坡也要去的人，对“前方还有八百级台阶”这类提示有着异常稳定的心理素质。别人把爬坡视为抵达风景前必须支付的成本，你却认为呼吸加快、视野展开和最终登顶本来就是同一段体验。你不是不知道累，只是不愿让一点坡度替自己做决定。越是需要付出体力的景色，越容易让你产生真实的获得感。你的旅行定律是：腿会酸，照片会糊，第二天可能会后悔，但站在山顶那一刻通常不会。",
    REST: "恭喜，你是景区长椅常驻人口，也是反对旅行绩效主义的坚定实践者。别人用步数证明一天没有浪费，你用舒适度判断这趟旅行是否值得。你并非缺乏探索欲，只是拒绝为了朋友圈九宫格把自己走成一块需要被搬回酒店的行李。你知道休息不是行程的空白，而是消化风景、恢复情绪和观察周围的必要环节。你的旅行真理朴素而可靠：能坐着欣赏的景色，不必站着受苦；能慢慢玩的假期，不必急着完成。",
    VIEW: "恭喜，你是风景大片生产者，面对山水时会自动进入宽银幕模式。你追求的不只是拍到一个景点，而是等待云、光、远山和人物在同一画面里达成短暂和解。你不是单纯为了发照片，因为真正打动你的首先是尺度感：人在巨大自然面前变得很小，日常烦恼也顺便缩了比例。你愿意为一个视野多走路、多等待，也愿意在最好的时刻放下手机看一会儿。你的原则是：照片负责保存画面，现场负责重启自己。",
    TOWN: "恭喜，你是古镇缓慢生活派，能够在一条老街上消磨掉半天而不产生任何进度焦虑。别人进入古镇先寻找必拍机位，你更容易被木门、石阶、小店和一杯茶留下。你不是效率低，而是理解古镇的正确打开方式从来不是冲刺。那些地方的价值不只在建筑年代，还在时间似乎走得比别处慢一点。你的旅行哲学是：如果到了古镇还要不停赶路，那只是把城市里的焦虑换了一套更古老的背景。",
    RAIN: "恭喜，你是贵州雨天漫游者，已经与天气的不确定性达成战略合作。别人看到降雨概率就焦虑地重排行程，你会开始寻找雾气、屋檐、湿润石板路和适合下雨天的室内空间。你不是喜欢淋雨，而是知道坏天气有时只是另一种滤镜。雨会取消一部分计划，也会赠送平日见不到的氛围和更安静的人群。你的旅行信条是：晴天负责看远方，雨天负责看质感；只要鞋袜还撑得住，旅程就没有被天气打败。",
    LUCK: "恭喜，你是走哪算哪幸运玩家，对攻略保持参考态度，对直觉保持正式授权。你可能没有最完整的清单，却经常在错误的路口遇见正确的小店，在临时改变后赶上意外的活动。你不是把一切交给运气，而是愿意给偶然性留下足够大的入口。计划型旅伴会担心你失控，但你知道旅行最珍贵的部分往往无法预约。你的幸运秘诀并不神秘：当别人只允许好事按计划发生时，你允许好事从任何方向出现。"
  };

  personas.forEach(persona => {
    persona.interpretation = interpretations[persona.code];
  });

  function scoreAnswers(answers) {
    const totals = {}, counts = {};
    questions.forEach((question, index) => {
      const selected = question.options[answers[index]];
      if (!selected) return;
      const dimensions = new Set(
        question.options.flatMap(option => Object.keys(option.weights))
      );
      dimensions.forEach(key => {
        const values = question.options.map(option => option.weights[key] || 0);
        const average = values.reduce((sum, value) => sum + value, 0) / values.length;
        const value = (selected.weights[key] || 0) - average;
        totals[key] = (totals[key] || 0) + value;
        counts[key] = (counts[key] || 0) + 1;
      });
    });
    const profile = {};
    const keys = new Set([...Object.keys(totals), ...personas.flatMap(p => Object.keys(p.prototype))]);
    keys.forEach(key => {
      const raw = totals[key] || 0;
      const divisor = Math.max(counts[key] || 1, 2);
      profile[key] = Math.max(0, Math.min(100, Math.round(50 + raw * 4 / divisor)));
    });
    return profile;
  }

  function similarity(profile, prototype) {
    const keys = Object.keys(prototype);
    const directionScore = keys.reduce((sum, key) => {
      const expected = prototype[key] - 50;
      const actual = (profile[key] ?? 50) - 50;
      if (!expected) return sum;
      const alignment = Math.sign(expected) === Math.sign(actual) ? 1 : -1;
      const strength = Math.min(Math.abs(actual) / Math.max(Math.abs(expected), 18), 1);
      return sum + alignment * strength;
    }, 0) / keys.length;
    const distanceScore = 1 - Math.sqrt(
      keys.reduce(
        (sum, key) => sum + Math.pow((profile[key] ?? 50) - prototype[key], 2),
        0
      ) / keys.length
    ) / 100;
    return Math.max(0, Math.min(1, 0.58 * ((directionScore + 1) / 2) + 0.42 * distanceScore));
  }

  function match(profile) {
    const ranked = personas.map(persona => ({...persona, similarity: similarity(profile, persona.prototype)}))
      .sort((a,b) => b.similarity - a.similarity);
    return {primary:ranked[0], secondary:ranked[1], profile};
  }

  window.QianBTI = {questions, personas, scoreAnswers, match};
})();
