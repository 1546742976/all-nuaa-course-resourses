#include <stdio.h>

int main(){
	printf("Please input char:\n");
	char str[100];
	gets(str);
	int i;
	int  big=0,small=0,number=0,space=0,other=0;
	for(i=0;str[i] != '\0';i++){
		char c=str[i];
		if(c>='A'&&c<='Z'){
			big++;
		}else if(c>='a'&&c<='z'){
			small++;
		}else if(c>='0'&&c<='9'){
			number++;
		}else if(c==' '){
			space++;
		}else{
			other++;
		}
	}
	printf("大写字母出现%d次\n",big);
	printf("小写字母出现%d次\n",small);
	printf("数字出现%d次\n",number);
	printf("空格出现%d次\n",space);
	printf("其他字符出现%d次\n",other);
	return 0;
}
