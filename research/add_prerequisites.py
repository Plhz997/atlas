"""Add curated, source-linked prerequisite candidates without deriving them from TOC order.
Endpoints are explicit official lesson IDs and mathematical Concept nodes. The rationale
is a modeling judgment; source excerpts substantiate the mathematical content of both ends.
"""
from pathlib import Path
import json,re,hashlib,collections,csv
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1];PUB=ROOT/'public/data';NOW=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds');REV='prerequisites-20261208-v1'
# predecessor > successor | required / recommended | concrete dependency rationale
CURATED='''
b1a:2524deea>b1a:45a1c85b#1～5的意义|recommended|在校园活动中逐一点数实物，为理解1～5表示物体个数提供具体经验。
b1a:45a1c85b#1～5的意义>b1a:32aff930|required|比较两组物体多少并用数表达，需先理解相应数表示的数量。
b1a:45a1c85b#1～5的意义>b1a:21fab431|required|用1～5的数解释合并后的总数量，需要理解这些数表示的个数。
b1a:45a1c85b#1～5的意义>b1a:0da8a119|required|用1～5的数解释去掉后剩余的数量，需要理解这些数表示的个数。
b1a:2a0eae67>b1a:21fab431|recommended|数的分与合为把两部分合成总量的加法提供操作和数量结构经验。
b1a:21fab431>b1a:0da8a119|recommended|把减法与已理解的加法合并情境对照，有助于理解总量与部分量及加减联系。
b1a:45a1c85b>b1a:63374f0f|recommended|把数数、读写和对应数量的经验迁移到6～9，延伸数的范围。
b1a:63374f0f>b1a:32da27ea|required|用数记录6和7的分解与组成，需要识别6和7及其数量意义。
b1a:63374f0f>b1a:845af17e|required|用数记录8和9的分解与组成，需要识别8和9及其数量意义。
b1a:32da27ea>b1a:07815274|recommended|6、7的分与合可用于说明相应加减算式的数量结构并帮助推算。
b1a:845af17e>b1a:df1f642c|recommended|8、9的组成可用于推算并解释相应加减法。
b1a:21fab431>b1a:4e9300c7|required|选择加法解答合并数量的实际问题，需要理解加法的含义。
b1a:0da8a119>b1a:49834875|required|选择减法解答去掉或求剩余的实际问题，需要理解减法的含义。
b1a:025eb1c5>b1a:c498aca2|required|解释10以内以10为总量的加减算式，需要理解10的数量与组成。
b1a:c498aca2>b1a:630133ba|required|连加、连减及加减混合以各步10以内加减运算为基础。
b1a:025eb1c5>b1a:7415785b|recommended|已认识10及其组成，有助于进一步把10个一作为一个十来理解。
b1a:7415785b>b1a:a3322c42|required|用一个十和几个一表示11～20，需要理解10个一组成1个十。
b1a:a3322c42>b1a:4868b198|required|解释十几加几及相应减法，需要理解十和一组成的两位数。
b1a:025eb1c5>b1a:997f0de7|required|凑十计算9加几，需要理解10的组成以及把另一个加数分成两部分。
b1a:997f0de7>b1a:761be111|recommended|先用9加几经历凑十过程，再迁移到8、7、6加几。
b1a:761be111>b1a:db848b0f|recommended|把拆分、凑十再相加的方法迁移到较小加数的进位加法。
b1a:dbffad54>b1b:064c0399|recommended|从立体实物的面抽象平面图形，可借助已辨认立体图形的经验。
b1a:997f0de7>b1b:ef1b990a|recommended|利用加减互逆关系想加算减时，9加几的事实可帮助求十几减9。
b1a:0da8a119>b1b:ef1b990a|required|解释退位减法的去掉、求剩余或求部分意义，需要已有减法概念。
b1b:ef1b990a>b1b:db87c960|recommended|十几减9的拆十或想加算减经验可迁移到减8、7、6。
b1a:a3322c42>b1b:752c43ba|recommended|十和一的位值经验扩展到100以内数的组成。
b1b:752c43ba>b1b:e0fe1ec3|required|读写100以内数，要能把数分解为几个十和几个一。
b1b:752c43ba>b1b:0f10564d|recommended|十个十累积到一百，可从已有十和一的组成经验认识新的计数单位。
b1b:e0fe1ec3>b1b:ba1db695|required|按十位、个位比较100以内数，需要识别数位及各位表示的数量。
b1b:752c43ba>b1b:574798d6|required|把两位数拆成几十和几进行不进位口算，需要理解数的组成。
b1a:997f0de7>b1b:8aa04122|required|两位数加一位数的进位口算中，个位部分使用20以内进位加法。
b1b:574798d6>b1b:8aa04122|recommended|在不进位口算的位值拆分方法上分析个位相加满十的情形。
b1b:ef1b990a>b1b:fb5fd7b6|required|两位数减一位数退位时，需要完成拆十后的十几减几。
b1b:9823a8e5>b1b:fb5fd7b6|recommended|先理解同数位相减，再处理个位不够减时从十位退一的变化。
b1b:e0fe1ec3>b1b:e4b610b5|required|列竖式让相同数位对齐，需要理解十位和个位的位值。
b1b:e4b610b5>b1b:45773dbd|recommended|笔算加法中的数位对齐经验，可用于解释笔算减法相同数位相减。
b1b:64427552>b1b:d4e172c0|recommended|明确相差量与两个数量的关系，有助于求比一个数多或少几的数。
b1b:d4e172c0>b1b:38016e4f|required|处理含相差关系的连续两问，需要能解决其中单步求多几或少几的问题。
b1a:21fab431>b2a:8fce0c20|required|把几个相同加数的和写成乘法，需要理解加法合并数量的意义。
b2a:8fce0c20>b2a:943ba3df|required|理解乘法口诀对应的几个几，需要理解乘法意义。
b2a:943ba3df>b2a:e9f72dec|recommended|借助已经历的口诀编制和解释方法，学习其他数的乘法口诀。
b2a:e9f72dec>b2a:f0174a51|recommended|把相同加数递增形成乘法口诀的方法迁移到6的乘法口诀。
b2a:8fce0c20>b2a:1461691c|required|说明乘加、乘减中先计算的乘积，需要理解乘法表示的数量。
b2a:4d536d15>b2a:4a5b5bbe|required|把按每份数求份数的分组活动写成除法，需要理解平均分。
b2a:396d5c90>b2a:bbb74eac|required|把按份数求每份数的活动写成除法，需要理解等分的平均分活动。
b2a:e9f72dec>b2a:d22ba17b|required|用2～6的乘法口诀求商，需要能解释并使用相应乘法口诀。
b2a:4a5b5bbe>b2a:d22ba17b|required|用口诀求商不仅找数，还需要明确除法算式中各数的意义。
b2a:943ba3df>b2a:1a1fd10f|recommended|把依据乘法意义编口诀的经验迁移到7的乘法口诀。
b2a:1a1fd10f>b2a:2520abb8|recommended|利用相邻乘法事实的递增关系编制和记忆8的乘法口诀。
b2a:2520abb8>b2a:46d7cb30|recommended|利用相邻乘法事实的递增关系编制和记忆9的乘法口诀。
b2a:2520abb8>b2a:96de97ee|required|用7、8的口诀求商，需要熟悉相应乘法事实。
b2a:46d7cb30>b2a:4a31893b|required|用9的口诀求商，需要熟悉9的乘法事实。
b2a:c8f12c55>b2a:1eddf485|recommended|以厘米建立长度单位和测量方法的经验后，再认识米及其与厘米的关系。
b2a:c8f12c55>b3a:3a9d2b83|recommended|把已有厘米的长度表象和测量经验扩展到毫米。
b2a:1eddf485>b3a:83ea5d7c|required|解释千米和米的换算，需要理解米这一长度单位。
b2a:a7000fce>b2a:2431454f|required|按东南西北设计路线，需要能辨认这四个方向及其相对关系。
b2a:384f2b20>b2a:ad836b3e|recommended|先体验按给定标准分类，再尝试自己选择分类标准。
b2a:ad836b3e>b2a:069097e1|recommended|理解分类标准可变化，有助于按多个层次逐步分类。
b2a:4a5b5bbe>b2b:62dbadf7|required|从平均分剩余的情境理解除法的余数，需要已有除法含义。
b2b:62dbadf7>b2b:490991a6|required|讨论余数小于除数，需要能解释余数和除数各表示什么。
b2b:2ed937b9>b2b:25a4993d|required|在竖式中试商并记录结果，需要识别除法竖式各部分和书写方式。
b2b:490991a6>b2b:25a4993d|required|判断试商是否合适，要以余数小于除数检验。
b2b:62dbadf7>b2b:35a15c75|required|用进一法或去尾法解释实际问题，需先理解商和余数的实际意义。
b2b:62dbadf7>b2b:0db5eda8|required|根据余数判断周期中的位置，需要理解有余数除法的商和余数。
b2a:8fce0c20>b2b:a2f22c38|required|把一个数量看作另一个数量的几份，需要理解每份数、份数和总数的乘法关系。
b2b:a2f22c38>b2b:49d470a7|required|求一个数是另一个数的几倍，需要理解倍表示两个数量之间的份数关系。
b2b:a2f22c38>b2b:67ea0078|required|求一个数的几倍，需要理解把一个数作为一份的数量关系。
b2b:67ea0078>b2b:8dfb5b24|recommended|对照已知一份求几份的乘法问题，理解已知几份求一份的逆向问题。
b1b:0f10564d>b2b:0b5191b5|recommended|把10个十是一百的进位单位经验迁移到10个百是一千。
b2b:615330d7>b2b:c86d485d|recommended|把几百、几十、几个一的组成经验扩展到千位。
b2b:0b5191b5>b2b:9660b8b0|recommended|借助相邻计数单位满十进一的经验认识万。
b2b:c86d485d>b2b:c3f77180|required|读万以内数，需要理解各位上的数字表示几个相应计数单位。
b2b:c3f77180>b2b:004c48ee|recommended|把按位值解释并读数的经验用于按数位书写数字。
b1b:e4b610b5>b2b:5c10ed60|recommended|将两位数笔算加法的相同数位对齐和满十进一迁移到更多数位。
b2b:5c10ed60>b2b:a72d4c0f|required|连续进位是对一次进位机制的重复应用，需要理解满十向前一位进一。
b1b:45773dbd>b2b:24d9ce43|recommended|把两位数退位减法的位值交换经验扩展到万以内。
b2b:24d9ce43>b2b:95751f7a|required|处理被减数中间有0的退位，需要理解逐级退位及各计数单位的十进关系。
b2a:96de97ee>b3b:ca46460e|required|除数是一位数的口算除法，需要使用相应表内除法事实。
b2b:25a4993d>b3b:e92da10f|required|一位数除两位数的笔算，使用除法竖式与试商方法。
b3b:e92da10f>b3b:9226dbeb|recommended|把逐位相除、记录商与余数的笔算方法扩展到三位数。
b3b:9226dbeb>b3b:0c3732d5|recommended|比较首位够除与不够除，明确从哪一位开始商及商的位数。
b3b:9226dbeb>b3b:d5e094f4|recommended|在逐位相除中分析某一位不够商1时用0占位的情况。
b3b:d5e094f4>b3b:dc4a6b4b|recommended|把商中间用0占位的位值理解迁移到商末尾有0的情形。
b2a:46d7cb30>b3a:2b8becff|required|两位数乘一位数口算中分解出的基本乘法，需要表内乘法事实。
b3a:2b8becff>b3a:f4e3ee1e|recommended|把按位分解后的部分积写在竖式中，联系口算和笔算的位值依据。
b3a:f4e3ee1e>b3a:9c089826|recommended|在不进位笔算的逐位乘基础上，处理积满十时的进位。
b3a:9c089826>b3a:99d1bdd2|required|连续进位需要正确处理每一位的乘积和前一位进上来的数。
b3a:551de6b3>b3a:9e722ed2|required|解释乘数中间或末尾有0的算法，需要知道0乘任何数得0。
b2a:8fce0c20>b3a:02a6c547|required|解释两级混合运算中先乘除的步骤，需要理解乘除运算的意义。
b3a:959794d9>b3a:02a6c547|recommended|比较同级运算与含两级运算，辨别计算顺序的差异。
b3a:02a6c547>b3a:0d943438|required|含小括号的两级运算仍需在各部分正确应用两级运算顺序。
b3a:0d943438>b4b:3580514f|recommended|把小括号改变顺序的经验扩展到同时含小括号、中括号的算式。
b2a:396d5c90>b3a:273b1e66|recommended|把平均分成相等份的操作经验用于从整体中认识二分之一。
b3a:273b1e66>b3a:32135d6a|recommended|把平均分成2份取1份的表示迁移到平均分成其他份数取1份。
b3a:32135d6a>b3a:87cbf5bb|required|用几分之一作为分数单位表示几分之几，需要先理解单位分数。
b3a:87cbf5bb>b3a:3d1e22f9|required|同分母分数加减按相同分数单位累计或减少，需要理解分数单位与份数。
b3a:87cbf5bb>b3a:c26db42e|recommended|把一个物体的平均分经验扩展到把一些物体看作整体“1”。
b3a:c26db42e>b5b:e305af0f|recommended|把已有整体“1”和平均分经验用于系统理解分数的意义。
b3a:32135d6a>b3b:2737635f|recommended|用十分之一、百分之一等分数联系小数表示，有助于理解小数。
b3b:2737635f>b3b:5d693955|required|比较小数大小需要理解各位数字所表示的数量。
b3b:2737635f>b3b:60db6648|required|解释同数位相加减的小数运算，需要理解小数的计数单位。
b3b:2737635f>b4b:38efeb08|recommended|把一位小数的初步经验扩展为十进分数与小数计数单位的系统认识。
b4b:38efeb08>b4b:866d9360|required|读写小数需要理解小数各数位和相应计数单位。
b4b:38efeb08>b4b:0755cdf2|required|解释小数末尾添0或去0数值不变，需要明确对应计数单位和数量。
b4b:866d9360>b4b:e4c4edd4|required|判断小数点移动后各位数字意义的变化，需要理解小数位值。
b4b:0755cdf2>b4b:309be799|required|将小数末尾补0后对齐计算，需要依据小数性质保证数值不变。
b3b:60db6648>b4b:309be799|recommended|把一位小数同单位相加减的算理扩展到多位小数。
b4b:309be799>b4b:e929145c|required|小数加减混合运算由各步小数加减法组成。
b4b:0144b108>b4b:1702855d|required|推广整数加法运算律到小数，需理解被推广的交换律和结合律。
b4b:38efeb08>b5a:344eef58|required|解释小数乘整数的积及其单位，需要理解小数的计数单位。
b4b:e4c4edd4>b5a:0c6fd32e|required|用转化为整数乘法解释小数点位置，需要理解小数点移动对应的倍数变化。
b5a:344eef58>b5a:0c6fd32e|recommended|先经历一个因数是小数的转化计算，再把方法扩展到两个因数都是小数。
b5a:0c6fd32e>b5a:a1200c28|required|处理积的小数位数不够的情形，需要先理解小数乘法确定小数位数的方法。
b4b:a1e1ed90>b5a:0e957d1e|required|把乘法运算律推广到小数，需要理解原有整数乘法运算律。
b3b:e92da10f>b5a:2ff62933|recommended|把整数除法逐位分配和商的位值方法迁移到除数是整数的小数除法。
b4b:e4c4edd4>b5a:66da5512|required|把小数除数变为整数时需同步扩大被除数，依靠小数点移动与数值变化的关系。
b5a:2ff62933>b5a:66da5512|required|将小数除法转化为除数是整数的除法后，需要能完成该除法计算。
b5a:2ff62933>b5a:f7ef6b72|recommended|观察小数除法中商和余数重复出现的现象，形成循环小数概念。
b5a:2ff62933>b5a:20daa343|required|对小数除法结果按情境取近似数，需要先求出并理解相应的商。
b2b:9660b8b0>b4a:54215797|recommended|把万以内相邻计数单位十进的经验扩展到十万、百万、千万和亿。
b4a:54215797>b4a:31da9c64|required|按数级书写亿以内数，需要理解每个数位的计数单位与组成。
b4a:54215797>b4a:4b974970|recommended|通过已有万级单位间十进关系，推广并整理更完整的十进计数体系。
b4a:4b974970>b4a:e700f59b|required|按数级读写亿以上数，需要理解数位顺序和十进计数法。
b4a:54215797>b4a:93cb98ed|required|以万、亿为单位改写数，需要理解相应计数单位及数级表示。
b3a:9c089826>b4a:7bbdcef5|recommended|多位数乘两位数把一个乘数分解成整十数与一位数，使用已有多位数乘一位数的方法。
b4a:7bbdcef5>b4a:7ed8628a|recommended|理解两部分积的数位关系后，再加入各步乘法进位。
b4a:7ed8628a>b4a:13005a18|recommended|在完整的两位数笔算乘法上，分析乘数含0时哪些部分积为0。
b4a:7bbdcef5>b4a:b78ab09c|recommended|结合已会计算的乘法实例观察因数改变与积变化的关系。
b4a:61e204c7>b4a:50f5ef79|required|用单价、数量、总价解决问题，需要知道三个量的意义与关系。
b4a:1e842258>b4a:1cc0e391|required|解决行程问题，需要明确速度、时间、路程之间的数量关系。
b5b:852ca31b>b5b:c32545b4|required|判定某数是否为2或5的倍数，需要理解倍数的意义。
b5b:852ca31b>b5b:996a4324|required|探究3的倍数特征，需要理解倍数的意义。
b5b:852ca31b>b5b:7ad23c26|required|根据因数个数区分质数与合数，需要理解因数的意义。
b5b:852ca31b>b5b:e5afcf6e|required|从两个数的因数中找公共部分，需要已有因数概念。
b5b:852ca31b>b5b:1c7d4ed8|required|从两个数的倍数中找共同倍数，需要已有倍数概念。
b5b:e305af0f>b5b:d5ecf805|required|把平均分的商用分数表示，需要理解分数的平均分含义。
b5b:e305af0f>b5b:77ab9781|required|按分子分母关系区分真分数与假分数，需要理解分子分母及分数大小意义。
b5b:e305af0f>b5b:4b988e76|required|解释分数基本性质，要能说明分子、分母与所表示数量的关系。
b5b:e5afcf6e>b5b:3bbdf725|required|用最大公因数约分，需要能求出分子、分母的最大公因数。
b5b:4b988e76>b5b:3bbdf725|required|约分改变分子分母但保持分数大小不变，其依据是分数基本性质。
b5b:1c7d4ed8>b5b:46aa43ae|required|以最小公倍数确定公分母，需要能求最小公倍数。
b5b:4b988e76>b5b:46aa43ae|required|通分须在分数大小不变的前提下统一分母，依据分数基本性质。
b5b:d5ecf805>b5b:6021d277|required|通过分子除以分母把分数化成小数，需要理解分数与除法的关系。
b3a:3d1e22f9>b5b:b0703186|recommended|把已有同分母分数按相同分数单位相加减的经验扩展到更一般分数。
b5b:46aa43ae>b5b:cc3b4cb3|required|异分母分数加减先通分，统一分数单位后才能累计或相减。
b5b:b0703186>b5b:cc3b4cb3|required|异分母分数通分后，需要会同分母分数加减。
b5b:cc3b4cb3>b5b:41487093|required|分数加减混合运算的每一步都要按分母情况正确进行加减。
b5b:e305af0f>b6a:fe5192eb|required|理解几个相同分数相加及对应乘法，需要明确分数表示的数量。
b6a:fe5192eb>b6a:896c1208|recommended|把分数乘整数的意义与算法经验拓展到一个数乘分数。
b5a:0c6fd32e>b6a:c797946f|required|含小数与分数的乘法选用小数计算时，需要已有小数乘法方法。
b5b:6021d277>b6a:c797946f|recommended|在小数和分数两种表示之间转化，有助于选择小数乘分数的计算方法。
b6a:896c1208>b6a:88688ced|required|分数混合运算的各步乘法，需要会计算分数乘法。
b6a:896c1208>b6a:97d25a06|required|连续求一个数的几分之几，需要理解并完成分数乘法。
b6a:896c1208>b6a:2715a586|required|用两个数相乘等于1判断倒数，需要能解释并计算相应分数乘法。
b6a:2715a586>b6a:a528ae0e|required|将分数除以非零整数转化为乘倒数，需要理解并求出该整数的倒数。
b6a:2715a586>b6a:9bfffeaa|required|一个数除以非零分数转化为乘这个分数的倒数，需要理解倒数。
b6a:896c1208>b6a:9bfffeaa|required|分数除法转化为乘法后，需要能完成相应的分数乘法计算。
b6a:9bfffeaa>b6a:52071a6f|required|已知部分量求单位“1”的数量关系常用分数除法，需理解相应除法意义与方法。
b5b:e305af0f>b6a:ff2b622e|recommended|借助分数表示部分与整体关系的经验，理解百分数表示两个数量的比率关系。
b5b:6021d277>b6a:ffc57e85|required|把计算得到的分数或小数表达为百分数，需要掌握分数、小数的互化。
b6a:ff2b622e>b6a:ffc57e85|required|选择比较标准并解释百分率，需要理解百分数表示的关系。
b6a:ff2b622e>b6a:2f9cd24b|required|解释求一个数的百分之几，需要明确百分数所表示的部分与标准量关系。
b6a:896c1208>b6a:2f9cd24b|recommended|将百分数视为相应分数后，可迁移求一个数几分之几的乘法模型。
b6a:2f9cd24b>b6a:73c12ac1|required|根据原价和折扣求现价，使用求一个数百分之几的数量关系。
b6a:2f9cd24b>b6a:66d24309|required|按本金和利率求利息，需要求本金的相应百分之几。
b6a:ff2b622e>b6a:86697304|required|求增长率要明确增长量相对于原量的百分比，需理解百分数比较标准。
b6a:52071a6f>b6a:d329fc8b|recommended|把已知部分量反求单位“1”的分数问题结构迁移到百分数变化问题。
b6a:86697304>b6a:30e8cb5d|required|分析连续价格变化，需要逐次求变化率并区分每一步的比较标准。
b6a:ff2b622e>b6b:beb59882|required|将成数解释为十分之几或百分之几，需要理解百分数含义。
b6a:2f9cd24b>b6b:be981ef3|required|按计税量和税率求应纳税额，使用求一个数百分之几的数量关系。
b5a:e486fa04>b6b:d72ca3e7|recommended|把字母表示加减数量关系的经验用于整理式与方程。
b6a:9bfffeaa>b6b:14bd57f7|recommended|用两个比值相等理解比例时，需要能求出并比较相应的商。
b6b:14bd57f7>b6b:c7e48c76|required|探索比例各项的关系，需要先理解比例由两个相等的比组成。
b6b:c7e48c76>b6b:1fd8671e|required|利用内项积等于外项积解比例，需要掌握比例基本性质。
b6b:14bd57f7>b6b:466c9fc2|required|理解比例尺为图上距离与实际距离的比，需要理解比值关系。
b6b:466c9fc2>b6b:b8b40580|recommended|将图上距离与实际距离的比例对应经验用于图形放大与缩小。
b6b:0cab20f5>b6b:01087d91|recommended|把比值一定的变化关系与乘积一定的变化关系对照，区分正比例和反比例。
b6b:01087d91>b6b:cc64a602|required|用正反比例关系列式解题，需要辨别题目中的正比例或反比例关系。
b1b:064c0399>b3b:b5794241|recommended|从辨认长方形、正方形的形状，进一步研究边和角的特征。
b2a:e3091837>b3a:2e95e0fd|recommended|通过线段的端点和可测量长度，对比射线、直线的延伸特征。
b3a:87f84d44>b3a:2e70646f|required|按角的大小认识直角、锐角、钝角，需要已有角的概念。
b3a:2e95e0fd>b4a:079dc40a|required|把角解释为射线绕端点旋转形成，需要辨认射线和端点。
b4a:079dc40a>b4a:bd1ca7f9|required|度量角的张开大小，需要先理解角及其大小所指的属性。
b4a:bd1ca7f9>b4a:64ff8d7d|required|用量角器读出角度，需要认识角的单位“度”和量角器刻度。
b4a:64ff8d7d>b4a:4e5140fa|recommended|把量角器上中心、零刻度与读刻度的方法用于按度数画角。
b3b:b5794241>b3b:a66f2339|required|推导长方形、正方形周长，需要明确各边的数量和长度关系。
b3b:29843de8>b3b:a66f2339|required|用边长求周长，需要理解周长是围成图形一周的长度。
b3b:7cb8a4d7>b3b:e756e4fa|required|为面积建立单位，需要理解所测量的是面的大小。
b3b:e756e4fa>b3b:662649ac|required|用面积单位的行列铺排解释长方形面积，需要理解面积单位。
b2a:8fce0c20>b3b:662649ac|required|把长方形单位方格总数表示为每行个数乘行数，需要乘法意义。
b3b:e756e4fa>b3b:1d61a9c3|required|探究面积单位间进率，需要明确各面积单位所表示的大小。
b3b:1d61a9c3>b3b:8b8b3ef9|required|按100的进率换算面积单位，需要理解相邻面积单位的进率。
b3a:2e70646f>b4a:a314f163|required|用相交成直角解释垂直，需要辨认直角。
b4a:a314f163>b4a:d1807d0e|required|过点画已知直线的垂线，需要理解两条直线垂直的含义。
b4a:a314f163>b4a:f88878a0|required|画平行线和理解线间距离，需要理解平行与垂直的位置关系。
b4a:a314f163>b4a:25e80a88|required|用两组对边分别平行定义平行四边形，需要理解平行。
b4a:a314f163>b4a:84d48b30|required|用只有一组对边平行辨认梯形，需要理解平行。
b4b:239285b7>b4b:e27fdff3|recommended|在已辨认三角形各边、角的基础上研究三边长度的限制关系。
b4a:64ff8d7d>b4b:5431f369|recommended|测量并比较三角形内角和时，已有量角经验可支持实验探究。
b4a:25e80a88>b5a:a32c1403|required|选择平行四边形的底和高并转化求面积，需要理解其基本特征。
b3b:662649ac>b5a:a32c1403|required|把平行四边形剪拼成长方形求面积，需要会计算长方形面积。
b4a:d1807d0e>b5a:a32c1403|required|正确确定平行四边形的高，需要理解点到对应底所在直线的垂直距离。
b5a:a32c1403>b5a:47547974|recommended|用两个相同三角形拼成平行四边形推导面积，可借助已学平行四边形面积。
b5a:a32c1403>b5a:ff9d1054|recommended|用两个相同梯形拼成平行四边形推导面积，可借助已学面积公式。
b5a:47547974>b5a:bd720a30|recommended|把组合图形分割为三角形等已学图形，需要相应基本图形面积方法。
b5a:ff9d1054>b5a:bd720a30|recommended|组合图形分割或添补为梯形时，需要会计算梯形面积。
b3b:8b8b3ef9>b5a:09998d0d|recommended|把较小面积单位的换算经验扩展到公顷、平方千米。
b1a:dbffad54>b5b:5ab888ed|recommended|从辨认长方体和正方体的外形，进一步研究面、棱、顶点的结构。
b5b:5ab888ed>b5b:132c042e|required|求长方体和正方体表面积，需要辨认各面以及对应的长宽高。
b3b:662649ac>b5b:132c042e|required|长方体表面积由长方形面积相加组成，需要会计算长方形面积。
b5b:acfc9c8c>b5b:85271896|required|探究体积单位进率，需要理解体积单位及其叠放方式。
b5b:acfc9c8c>b5b:670a720f|required|区分容积和体积并选取容积单位，需要已有空间大小及体积单位经验。
b5b:acfc9c8c>b5b:8c1e3344|required|用排水或等积转化求不规则物体体积，需要理解体积的意义。
b3b:662649ac>b5b:8c1e3344|recommended|排水法若转化为长方体水位变化，计算底面积有助于求增加的水体积。
b6a:2b681d82>b6a:9cfed8c4|required|辨认扇形的圆弧、半径和圆心角，需要先认识圆及其基本要素。
b6a:2b681d82>b6a:478d7ef9|required|使用直径、半径研究圆周长，需要理解同圆中半径与直径的关系。
b3b:29843de8>b6a:478d7ef9|required|研究圆的周长，需要理解周长表示封闭图形边界一周的长度。
b6a:2b681d82>b6a:14c741e8|required|用半径解释圆面积公式，需要先理解圆和半径。
b3b:662649ac>b6a:14c741e8|recommended|将圆分割转化成近似长方形推导面积，可借助长方形面积公式。
b6a:14c741e8>b6a:f4daf81e|required|求圆环或变形图形面积时，需要先会计算圆面积。
b6a:14c741e8>b6b:38bc97cc|required|求圆柱上下底面面积，需要会根据半径计算圆面积。
b6b:731e086c>b6b:38bc97cc|required|区分圆柱侧面和两个底面并解释展开图，需要认识圆柱特征。
b6a:478d7ef9>b6b:38bc97cc|required|用侧面展开的长方形计算侧面积时，长等于底面周长，需要会求圆周长。
b6a:14c741e8>b6b:768d72f4|required|用底面积乘高计算圆柱体积，需要会计算圆形底面积。
b5b:acfc9c8c>b6b:768d72f4|required|讨论圆柱占据空间的大小，需要理解体积及相应单位。
b6b:eb70de9c>b6b:06abed83|required|研究圆锥体积，需要能识别圆锥的底面、高等要素。
b6b:768d72f4>b6b:06abed83|recommended|用等底等高圆柱与圆锥比较推导圆锥体积，可借助圆柱体积方法。
b3b:d31c6554>b4b:351d7d1b|recommended|从直观辨认轴对称图形，进一步研究对应点与对称轴的关系。
b3b:128071e9>b5a:d38c95c6|recommended|从辨认生活中的平移现象，发展到按方向和距离画平移图形。
b3b:4712af0e>b5a:9e4e705f|recommended|从辨认旋转现象，发展到用中心、方向、角度描述并作图。
b4b:351d7d1b>b5a:ee894c9a|recommended|将已有轴对称对应点经验用于更系统的特征分析和作图。
b5a:ee894c9a>b5a:79bc938a|recommended|按轴对称设计图案时，需要掌握相应对称作图方法。
b5a:d38c95c6>b5a:79bc938a|recommended|按平移设计图案时，需要能确定移动方向和距离。
b5a:9e4e705f>b5a:79bc938a|recommended|按旋转设计图案时，需要能确定旋转的中心、方向和角度。
b2a:a7000fce>b4a:eaa39452|recommended|已有基本方向经验，有助于在校园中进一步辨认方位和描述路线。
b4a:eaa39452>b4a:808ec437|recommended|把实地辨认参照点和方位的经验用于绘制藏宝图。
b4a:808ec437>b4a:39a9551b|recommended|先能绘制并解释藏宝图，有助于按图组织藏宝与寻宝活动。
b4a:eaa39452>b6a:b2d50e76|recommended|在简单方向和路线的基础上，用更精确的方向与距离确定位置。
b6a:b2d50e76>b6a:39bdd554|required|分段描述运动路线，需要能确定每段的方向和距离。
b2a:384f2b20>b3b:78b94a53|recommended|按标准分类和记录的经验，可用于设计并实施简单的数据收集。
b3b:78b94a53>b3b:90c4bc93|required|用复式统计表表达实际数据，需要先获得并记录相应数据。
b3b:78b94a53>b3b:cb4ae28b|required|分段整理实际数据，需要先获得可供整理的数据。
b3b:90c4bc93>b4a:3325176b|recommended|把表格中类别与数量的一一对应经验迁移到条形图表达。
b4a:3325176b>b4a:84f90fcc|recommended|在一格表示1的基础上，根据数据范围选择一格表示多个单位。
b4a:84f90fcc>b4a:3b17a144|recommended|已有刻度和条形数量表示经验，可用于比较多组数据的复式条形图。
b3b:78b94a53>b4b:e3e12e3d|recommended|从一组收集到的数据中讨论总体水平，为理解平均数提供具体对象。
b4b:38deb080>b5b:be983a5b|recommended|把统计图中横纵轴、刻度和数据点的经验用于理解折线图表达变化趋势。
b5b:be983a5b>b5b:4854996f|required|复式折线统计图同时呈现多组折线，需要先理解单式折线统计图的表达方法。
b5a:b91db03c>b5a:ed443d71|required|通过实验比较可能性的大小，需要先辨认可能、不可能和一定等随机现象。
b5a:ed443d71>b5a:46c00948|recommended|先积累重复实验比较可能性大小的经验，再根据结果反推条件。
b5a:ed443d71>b5a:e5b53cac|recommended|用实验记录判断掷出结果的可能性，可借助已有随机实验经验。
b6a:ffc57e85>b6a:00b4886f|recommended|节水主题中若需比较用水数据的百分率，可使用已有百分率计算与解释方法。
b5b:be983a5b>b6a:ea4b6e1c|recommended|分析体育成绩随时间的变化时，折线图可支持数据表达和解释。
b4b:e3e12e3d>b6a:ea4b6e1c|recommended|用多次成绩的平均水平分析体育数据时，需要理解平均数的意义。
'''

def digest(*parts):return hashlib.sha1('|'.join(parts).encode()).hexdigest()[:16]
def build():
 state=json.loads((ROOT/'data/seed.json').read_text());g=state['graph'];old={e['id']for e in g['edges']if e['id'].startswith('prereq-')};g['edges']=[e for e in g['edges']if e['id']not in old];g['evidence']=[e for e in g['evidence']if e['target_id']not in old]
 nodes={n['id']:n for n in g['nodes']};out=collections.defaultdict(list);parent={};evs={e['id']:e for e in g['evidence']};sources={s['id']:s for s in g['sources']}
 for e in g['edges']:
  out[(e['source'],e['type'])].append(e['target'])
  if e['type']in ['HAS_UNIT','HAS_SECTION','HAS_SUBSECTION','HAS_POINT','HAS_SUBPOINT','MAPS_TO']:parent[e['target']]=e['source']
 def book_of(id):
  seen=set()
  while nodes[id]['type']!='Textbook':
   if id in seen or id not in parent:return None
   seen.add(id);id=parent[id]
  return id
 def endpoint(ref):
  b,p=ref.split(':');p,_,leaf=p.partition('#');sections=[n for n in g['nodes']if n['type']=='Section'and n['properties']['official_id'].startswith(p)and book_of(n['id'])==b];assert len(sections)==1,ref
  sec=sections[0];kps=out[(sec['id'],'HAS_POINT')];assert len(kps)==1,ref;kp=kps[0]
  if leaf:
   subs=[x for x in out[(kp,'HAS_SUBPOINT')]if nodes[x]['name']==leaf];assert len(subs)==1,ref;kp=subs[0]
  cs=out[(kp,'MAPS_TO')];assert len(cs)==1,ref
  return {'book_id':b,'section_id':sec['id'],'section_name':sec['name'],'point_id':kp,'concept_id':cs[0],'point_name':nodes[kp]['name'],'book_name':nodes[b]['name']}
 docs={}
 def evidence_for(ep,edge,side):
  cn=nodes[ep['concept_id']];entries=[evs[x]for x in cn['evidence_ids']];entry=next((e for e in entries if sources[e['source_id']]['document_type']=='teaching_design'),entries[0]);sid=entry['source_id']
  if sid not in docs:docs[sid]=json.loads((PUB/'source-text'/(sid+'.json')).read_text())
  pages=docs[sid]['pages'];page=next((p for p in pages if p['number']==entry['pdf_page']),pages[0]);quote=entry['excerpt']
  # A destination's explicit recall/dependency sentence is preferred when available.
  if side=='target':
   candidates=[]
   for pg in pages:
    for line in re.split(r'[。；\n]',pg['text']):
     line=re.sub(r'\s+','',line)
     if 18<=len(line)<=220 and re.search('基础上|已经学|学过|复习|迁移',line):candidates.append((pg['number'],line))
   if candidates:
    labels=ep.get('predecessor_hint','');grams={labels[i:i+2]for i in range(len(labels)-1)}-{'认识','的认','方法','问题','解决','复习'}
    ranked=sorted(candidates,key=lambda pair:sum(w in pair[1]for w in grams),reverse=True)
    if sum(w in ranked[0][1]for w in grams)>=2:page={'number':ranked[0][0]};quote=ranked[0][1]
  eid='prereq-evidence-'+digest(edge['id'],side,sid);edge['evidence_ids'].append(eid);g['evidence'].append({'id':eid,'source_id':sid,'target_kind':'edge','target_id':edge['id'],'field_path':'/rationale','pdf_page':page['number'],'printed_page':'','locator':('前置知识内容'if side=='source'else'后续任务内容')+' · 来源物理页','excerpt':quote[:550],'support_mode':'interpretive','note':'原文支持该端的数学内容；先修方向、强度与适用范围是结合两端内容作出的建模判断，仍待人工审核。'})
 records=[];pairs=set()
 for line in CURATED.strip().splitlines():
  refs,strength,reason=line.split('|');a,b=map(endpoint,refs.split('>'));assert a['section_id']!=b['section_id'],line;pair=(a['concept_id'],b['concept_id']);assert pair not in pairs,line;pairs.add(pair)
  eid='prereq-'+digest(*pair);different_version=(nodes['ed-'+a['book_id']]['properties']['edition_label']=='旧教材')!=(nodes['ed-'+b['book_id']]['properties']['edition_label']=='旧教材')
  edge={'id':eid,'type':'PREREQUISITE_OF','source':pair[0],'target':pair[1],'description':'先学知识指向后学知识；'+('跨版本衔接候选，须核对教学范围。'if different_version else'保留具体教材课题语境。'),'rationale':reason,'review_status':'pending','origin':'model_inferred','evidence_ids':[],'schema_version':g['schema_version'],'revision':1,'created_at':NOW,'updated_at':NOW,'reviewer':'','applicable_textbook_ids':list(dict.fromkeys([a['book_id'],b['book_id']])),'strength':strength};g['edges'].append(edge);evidence_for(a,edge,'source');evidence_for({**b,'predecessor_hint':a['section_name']+a['point_name']},edge,'target')
  records.append({'id':eid,'source':a,'target':b,'strength':strength,'rationale':reason,'cross_book':a['book_id']!=b['book_id'],'cross_version':different_version,'evidence_ids':edge['evidence_ids']})
 adj=collections.defaultdict(list)
 for e in g['edges']:
  if e['type']=='PREREQUISITE_OF':adj[e['source']].append(e['target'])
 done=set();active=set()
 def visit(x):
  assert x not in active,'Cycle at '+x
  if x in done:return
  active.add(x)
  for y in adj[x]:visit(y)
  active.remove(x);done.add(x)
 for x in list(adj):visit(x)
 state['prerequisite_revision']=REV
 (ROOT/'data/seed.json').write_text(json.dumps(state,ensure_ascii=False,separators=(',',':')))
 # Keep every same-book first-grade relation in the initial full-book preview.
 small=json.loads((ROOT/'data/preview-v3.json').read_text());ids={n['id']for n in small['graph']['nodes']};small['graph']['edges']=[e for e in small['graph']['edges']if not e['id'].startswith('prereq-')];small['graph']['evidence']=[e for e in small['graph']['evidence']if not e['id'].startswith('prereq-')];added=[e for e in g['edges']if e['type']=='PREREQUISITE_OF'and e['source']in ids and e['target']in ids];eids={e['id']for e in added};small['graph']['edges']+=added;small['graph']['evidence']+=[e for e in g['evidence']if e['target_id']in eids];small['prerequisite_revision']=REV;(ROOT/'data/preview-v3.json').write_text(json.dumps(small,ensure_ascii=False,separators=(',',':')))
 summary={'revision':REV,'total':len(records),'required':sum(r['strength']=='required'for r in records),'recommended':sum(r['strength']=='recommended'for r in records),'cross_book':sum(r['cross_book']for r in records),'cross_version':sum(r['cross_version']for r in records),'books':{b:sum(r['source']['book_id']==b or r['target']['book_id']==b for r in records)for b in sorted({x['book_id']for r in records for x in[r['source'],r['target']]})},'notes':['只生成清单中逐条论证的直接依赖；不把教材次序自动转成先修关系。','必要与建议均为针对具体课题任务的待审判断；跨版本单独标记。','每条关系包含两端原文定位；间接前置从直接边推得，不另伪造证据。'],'relations':records}
 (PUB/'prerequisites.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));coverage=json.loads((PUB/'coverage.json').read_text());coverage['totals'].update(edges=len(g['edges']),evidence=len(g['evidence']),prerequisites=len(records));(PUB/'coverage.json').write_text(json.dumps(coverage,ensure_ascii=False,separators=(',',':')))
 output=ROOT.parent/'outputs';(output/'小学数学十二册_先修关系_v0.1.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
 with(output/'小学数学十二册_先修关系_v0.1.csv').open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f);w.writerow(['关系ID','前置册次','前置课题','后续册次','后续课题','强度','理由','跨版本','证据ID'])
  for r in records:w.writerow([r['id'],r['source']['book_name'],r['source']['section_name'],r['target']['book_name'],r['target']['section_name'],r['strength'],r['rationale'],r['cross_version'],';'.join(r['evidence_ids'])])
 print(json.dumps({k:v for k,v in summary.items()if k!='relations'},ensure_ascii=False,indent=2))
if __name__=='__main__':build()
